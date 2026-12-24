from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Iterable

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from ..config import settings
from ..models import AppSettings, BoardItem, Part, Plan, Step
from ..schemas import (
    BoardItemInput,
    BoardItemResponse,
    PartInput,
    PartResponse,
    PartUpdate,
    PlanCreate,
    PlanDetailResponse,
    PlanSummaryResponse,
    PlanUpdate,
    SettingsResponse,
    SettingsUpdate,
    StepInput,
    StepResponse,
    StepUpdate,
    VerificationResultResponse,
)
from .lumber_catalog import get_lumber_size, normalize_nominal_size, normalize_thickness
from .solver import BoardSpec, PartSpec, suggest_boards, verify_cart
from .svg_sanitize import sanitize_svg


def get_or_create_settings(db: Session) -> AppSettings:
    row = db.get(AppSettings, 1)
    if row is None:
        row = AppSettings(
            id=1,
            default_min_board_ft=settings.default_min_board_ft,
            default_max_board_ft=settings.default_max_board_ft,
            default_min_end_waste_in=settings.default_min_end_waste_in,
            default_kerf_in=settings.default_kerf_in,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def serialize_settings(row: AppSettings) -> SettingsResponse:
    return SettingsResponse(
        default_min_board_ft=row.default_min_board_ft,
        default_max_board_ft=row.default_max_board_ft,
        default_min_end_waste_in=row.default_min_end_waste_in,
        default_kerf_in=row.default_kerf_in,
    )


def update_settings(db: Session, payload: SettingsUpdate) -> SettingsResponse:
    row = get_or_create_settings(db)
    if payload.default_min_board_ft is not None:
        row.default_min_board_ft = payload.default_min_board_ft
    if payload.default_max_board_ft is not None:
        row.default_max_board_ft = payload.default_max_board_ft
    if row.default_min_board_ft > row.default_max_board_ft:
        raise ValueError("default_min_board_ft cannot exceed default_max_board_ft.")
    if payload.default_min_end_waste_in is not None:
        row.default_min_end_waste_in = payload.default_min_end_waste_in
    if payload.default_kerf_in is not None:
        row.default_kerf_in = payload.default_kerf_in
    db.commit()
    db.refresh(row)
    return serialize_settings(row)


def _parts_to_specs(parts: Iterable[Part]) -> list[PartSpec]:
    return [
        PartSpec(
            part_id=p.id,
            name=p.name,
            group_name=p.group_name,
            nominal_thickness=p.nominal_thickness,
            material=p.material,
            width_in=p.width_in,
            length_in=p.length_in,
            qty=p.qty,
            can_glue_up=p.can_glue_up,
        )
        for p in parts
    ]


def _boards_to_specs(boards: Iterable[BoardItem]) -> list[BoardSpec]:
    return [
        BoardSpec(
            nominal_size=b.nominal_size,
            length_ft=b.length_ft,
            material=b.material,
            qty=b.qty,
        )
        for b in boards
    ]


def serialize_part(p: Part) -> PartResponse:
    return PartResponse(
        id=p.id,
        plan_id=p.plan_id,
        name=p.name,
        group_name=p.group_name,
        nominal_thickness=p.nominal_thickness,
        material=p.material,
        width_in=p.width_in,
        length_in=p.length_in,
        qty=p.qty,
        can_glue_up=p.can_glue_up,
        notes=p.notes,
        is_cut=p.is_cut,
        sort_order=p.sort_order,
    )


def serialize_step(s: Step) -> StepResponse:
    return StepResponse(
        id=s.id,
        plan_id=s.plan_id,
        step_number=s.step_number,
        title=s.title,
        summary_md=s.summary_md,
        diagram_svg=s.diagram_svg,
        image_url=f"/uploads/{s.image_filename}" if s.image_filename else None,
        is_done=s.is_done,
    )


def serialize_board_item(b: BoardItem) -> BoardItemResponse:
    lumber = get_lumber_size(b.nominal_size)
    return BoardItemResponse(
        id=b.id,
        plan_id=b.plan_id,
        list_kind=b.list_kind,  # type: ignore[arg-type]
        nominal_size=lumber.nominal_size,
        nominal_thickness=lumber.nominal_thickness,
        actual_width_in=lumber.actual_width_in,
        actual_thickness_in=lumber.actual_thickness_in,
        length_ft=b.length_ft,
        material=b.material,
        qty=b.qty,
        in_cart=b.in_cart,
        sort_order=b.sort_order,
    )


def _load_plan(db: Session, plan_id: int) -> Plan | None:
    stmt = (
        select(Plan)
        .options(
            selectinload(Plan.parts),
            selectinload(Plan.steps),
            selectinload(Plan.board_items),
        )
        .execution_options(populate_existing=True)
        .where(Plan.id == plan_id)
    )
    return db.scalars(stmt).first()


def verify_plan_cart(plan: Plan, override_boards: list[BoardSpec] | None = None) -> VerificationResultResponse:
    cart_items = [b for b in plan.board_items if b.list_kind == "cart"]
    board_specs = override_boards if override_boards is not None else _boards_to_specs(cart_items)
    raw = verify_cart(
        parts=_parts_to_specs(plan.parts),
        cart_boards=board_specs,
        min_end_waste_in=plan.min_end_waste_in,
        kerf_in=plan.kerf_in,
    )
    return VerificationResultResponse.model_validate(raw)


def serialize_plan_detail(plan: Plan) -> PlanDetailResponse:
    suggested = [b for b in plan.board_items if b.list_kind == "suggested"]
    cart = [b for b in plan.board_items if b.list_kind == "cart"]
    verification = verify_plan_cart(plan)
    return PlanDetailResponse(
        id=plan.id,
        title=plan.title,
        description=plan.description,
        source_notes=plan.source_notes,
        min_board_length_ft=plan.min_board_length_ft,
        max_board_length_ft=plan.max_board_length_ft,
        min_end_waste_in=plan.min_end_waste_in,
        kerf_in=plan.kerf_in,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
        parts=[serialize_part(p) for p in plan.parts],
        steps=[serialize_step(s) for s in plan.steps],
        suggested_boards=[serialize_board_item(b) for b in suggested],
        cart_boards=[serialize_board_item(b) for b in cart],
        verification=verification,
    )


def list_plans(db: Session) -> list[PlanSummaryResponse]:
    stmt = (
        select(Plan)
        .options(
            selectinload(Plan.parts),
            selectinload(Plan.steps),
            selectinload(Plan.board_items),
        )
        .order_by(desc(Plan.updated_at), desc(Plan.id))
    )
    plans = db.scalars(stmt).all()
    summaries: list[PlanSummaryResponse] = []
    for plan in plans:
        cart = [b for b in plan.board_items if b.list_kind == "cart"]
        ver = verify_plan_cart(plan)
        summaries.append(
            PlanSummaryResponse(
                id=plan.id,
                title=plan.title,
                description=plan.description,
                part_count=sum(p.qty for p in plan.parts),
                parts_cut_count=sum(p.qty for p in plan.parts if p.is_cut),
                step_count=len(plan.steps),
                steps_done_count=sum(1 for s in plan.steps if s.is_done),
                cart_board_count=sum(b.qty for b in cart),
                cart_sufficient=ver.sufficient,
                updated_at=plan.updated_at,
            )
        )
    return summaries


def get_plan_detail(db: Session, plan_id: int) -> PlanDetailResponse | None:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return None
    return serialize_plan_detail(plan)


def _normalize_board_inputs(items: list[BoardItemInput]) -> list[BoardSpec]:
    specs: list[BoardSpec] = []
    for item in items:
        norm_size = normalize_nominal_size(item.nominal_size)
        specs.append(
            BoardSpec(
                nominal_size=norm_size,
                length_ft=float(item.length_ft),
                material=item.material.strip() or "General",
                qty=item.qty,
            )
        )
    return specs


def _replace_board_list(
    db: Session,
    plan: Plan,
    list_kind: str,
    specs: list[BoardSpec],
    in_cart_flags: list[bool] | None = None,
) -> None:
    for existing in [b for b in plan.board_items if b.list_kind == list_kind]:
        db.delete(existing)
    db.flush()
    for idx, spec in enumerate(specs):
        in_cart = in_cart_flags[idx] if in_cart_flags and idx < len(in_cart_flags) else False
        db.add(
            BoardItem(
                plan_id=plan.id,
                list_kind=list_kind,
                nominal_size=normalize_nominal_size(spec.nominal_size),
                length_ft=float(spec.length_ft),
                material=(spec.material or "General").strip() or "General",
                qty=int(spec.qty),
                in_cart=in_cart,
                sort_order=idx,
            )
        )


def _add_parts_to_plan(db: Session, plan: Plan, parts: list[PartInput]) -> None:
    for idx, p in enumerate(parts):
        db.add(
            Part(
                plan_id=plan.id,
                name=p.name.strip(),
                group_name=p.group_name.strip() or "General",
                nominal_thickness=normalize_thickness(p.nominal_thickness),
                material=p.material.strip() or "General",
                width_in=float(p.width_in),
                length_in=float(p.length_in),
                qty=int(p.qty),
                can_glue_up=bool(p.can_glue_up),
                notes=p.notes or "",
                is_cut=bool(p.is_cut),
                sort_order=p.sort_order if p.sort_order else idx,
            )
        )


def _add_steps_to_plan(db: Session, plan: Plan, steps: list[StepInput]) -> None:
    for s in steps:
        clean_svg = sanitize_svg(s.diagram_svg)
        db.add(
            Step(
                plan_id=plan.id,
                step_number=int(s.step_number),
                title=s.title.strip(),
                summary_md=s.summary_md or "",
                diagram_svg=clean_svg,
                is_done=bool(s.is_done),
            )
        )


def create_plan(db: Session, payload: PlanCreate) -> PlanDetailResponse:
    app_cfg = get_or_create_settings(db)
    min_ft = payload.min_board_length_ft if payload.min_board_length_ft is not None else app_cfg.default_min_board_ft
    max_ft = payload.max_board_length_ft if payload.max_board_length_ft is not None else app_cfg.default_max_board_ft
    if min_ft > max_ft:
        raise ValueError("min_board_length_ft cannot exceed max_board_length_ft.")
    min_waste = payload.min_end_waste_in if payload.min_end_waste_in is not None else app_cfg.default_min_end_waste_in
    kerf = payload.kerf_in if payload.kerf_in is not None else app_cfg.default_kerf_in

    plan = Plan(
        title=payload.title.strip(),
        description=payload.description or "",
        source_notes=payload.source_notes or "",
        min_board_length_ft=min_ft,
        max_board_length_ft=max_ft,
        min_end_waste_in=min_waste,
        kerf_in=kerf,
    )
    db.add(plan)
    db.flush()

    _add_parts_to_plan(db, plan, payload.parts)
    _add_steps_to_plan(db, plan, payload.steps)
    db.flush()
    db.refresh(plan, ["parts"])

    if payload.suggested_boards is not None:
        suggested_specs = _normalize_board_inputs(payload.suggested_boards)
    else:
        suggested_specs = suggest_boards(
            parts=_parts_to_specs(plan.parts),
            min_board_length_ft=plan.min_board_length_ft,
            max_board_length_ft=plan.max_board_length_ft,
            min_end_waste_in=plan.min_end_waste_in,
            kerf_in=plan.kerf_in,
        )

    _replace_board_list(db, plan, "suggested", suggested_specs)
    _replace_board_list(db, plan, "cart", suggested_specs)

    db.commit()
    loaded = _load_plan(db, plan.id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def update_plan(db: Session, plan_id: int, payload: PlanUpdate) -> PlanDetailResponse | None:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return None

    if payload.title is not None:
        plan.title = payload.title.strip()
    if payload.description is not None:
        plan.description = payload.description
    if payload.source_notes is not None:
        plan.source_notes = payload.source_notes
    if payload.min_board_length_ft is not None:
        plan.min_board_length_ft = payload.min_board_length_ft
    if payload.max_board_length_ft is not None:
        plan.max_board_length_ft = payload.max_board_length_ft
    if plan.min_board_length_ft > plan.max_board_length_ft:
        raise ValueError("min_board_length_ft cannot exceed max_board_length_ft.")
    if payload.min_end_waste_in is not None:
        plan.min_end_waste_in = payload.min_end_waste_in
    if payload.kerf_in is not None:
        plan.kerf_in = payload.kerf_in

    parts_changed = False
    if payload.parts is not None:
        for existing in list(plan.parts):
            db.delete(existing)
        db.flush()
        _add_parts_to_plan(db, plan, payload.parts)
        parts_changed = True

    if payload.steps is not None:
        for existing in list(plan.steps):
            db.delete(existing)
        db.flush()
        _add_steps_to_plan(db, plan, payload.steps)

    db.flush()
    db.refresh(plan, ["parts", "board_items"])

    if payload.suggested_boards is not None:
        suggested_specs = _normalize_board_inputs(payload.suggested_boards)
        _replace_board_list(db, plan, "suggested", suggested_specs)
        if payload.reset_cart_to_suggested:
            _replace_board_list(db, plan, "cart", suggested_specs)
    elif parts_changed:
        suggested_specs = suggest_boards(
            parts=_parts_to_specs(plan.parts),
            min_board_length_ft=plan.min_board_length_ft,
            max_board_length_ft=plan.max_board_length_ft,
            min_end_waste_in=plan.min_end_waste_in,
            kerf_in=plan.kerf_in,
        )
        _replace_board_list(db, plan, "suggested", suggested_specs)
        if payload.reset_cart_to_suggested:
            _replace_board_list(db, plan, "cart", suggested_specs)
    elif payload.reset_cart_to_suggested:
        suggested = _boards_to_specs([b for b in plan.board_items if b.list_kind == "suggested"])
        _replace_board_list(db, plan, "cart", suggested)

    plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def delete_plan(db: Session, plan_id: int) -> bool:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return False
    # Clean up uploaded step images for this plan
    for step in plan.steps:
        if step.image_filename:
            img_path = settings.uploads_dir / step.image_filename
            if img_path.exists():
                img_path.unlink(missing_ok=True)
    db.delete(plan)
    db.commit()
    return True


def add_part(db: Session, plan_id: int, payload: PartInput) -> PlanDetailResponse | None:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return None
    next_order = max((p.sort_order for p in plan.parts), default=-1) + 1
    db.add(
        Part(
            plan_id=plan.id,
            name=payload.name.strip(),
            group_name=payload.group_name.strip() or "General",
            nominal_thickness=normalize_thickness(payload.nominal_thickness),
            material=payload.material.strip() or "General",
            width_in=float(payload.width_in),
            length_in=float(payload.length_in),
            qty=int(payload.qty),
            can_glue_up=bool(payload.can_glue_up),
            notes=payload.notes or "",
            is_cut=bool(payload.is_cut),
            sort_order=payload.sort_order if payload.sort_order else next_order,
        )
    )
    plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def update_part(db: Session, plan_id: int, part_id: int, payload: PartUpdate) -> PlanDetailResponse | None:
    part = db.scalars(select(Part).where(Part.id == part_id, Part.plan_id == plan_id)).first()
    if part is None:
        return None
    if payload.name is not None:
        part.name = payload.name.strip()
    if payload.group_name is not None:
        part.group_name = payload.group_name.strip() or "General"
    if payload.nominal_thickness is not None:
        part.nominal_thickness = normalize_thickness(payload.nominal_thickness)
    if payload.material is not None:
        part.material = payload.material.strip() or "General"
    if payload.width_in is not None:
        part.width_in = float(payload.width_in)
    if payload.length_in is not None:
        part.length_in = float(payload.length_in)
    if payload.qty is not None:
        part.qty = int(payload.qty)
    if payload.can_glue_up is not None:
        part.can_glue_up = bool(payload.can_glue_up)
    if payload.notes is not None:
        part.notes = payload.notes
    if payload.is_cut is not None:
        part.is_cut = bool(payload.is_cut)
    if payload.sort_order is not None:
        part.sort_order = int(payload.sort_order)

    plan = db.get(Plan, plan_id)
    if plan is not None:
        plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def delete_part(db: Session, plan_id: int, part_id: int) -> PlanDetailResponse | None:
    part = db.scalars(select(Part).where(Part.id == part_id, Part.plan_id == plan_id)).first()
    if part is None:
        return None
    db.delete(part)
    plan = db.get(Plan, plan_id)
    if plan is not None:
        plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def update_step(db: Session, plan_id: int, step_id: int, payload: StepUpdate) -> PlanDetailResponse | None:
    step = db.scalars(select(Step).where(Step.id == step_id, Step.plan_id == plan_id)).first()
    if step is None:
        return None
    if payload.step_number is not None:
        step.step_number = int(payload.step_number)
    if payload.title is not None:
        step.title = payload.title.strip()
    if payload.summary_md is not None:
        step.summary_md = payload.summary_md
    if payload.diagram_svg is not None:
        step.diagram_svg = sanitize_svg(payload.diagram_svg)
    if payload.is_done is not None:
        step.is_done = bool(payload.is_done)
    plan = db.get(Plan, plan_id)
    if plan is not None:
        plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def set_step_image(db: Session, plan_id: int, step_id: int, filename: str | None) -> PlanDetailResponse | None:
    step = db.scalars(select(Step).where(Step.id == step_id, Step.plan_id == plan_id)).first()
    if step is None:
        return None
    if step.image_filename and step.image_filename != filename:
        old = settings.uploads_dir / step.image_filename
        if old.exists():
            old.unlink(missing_ok=True)
    step.image_filename = filename
    plan = db.get(Plan, plan_id)
    if plan is not None:
        plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def replace_cart_boards(
    db: Session,
    plan_id: int,
    boards: list[BoardItemInput],
) -> PlanDetailResponse | None:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return None
    specs = _normalize_board_inputs(boards)
    flags = [bool(b.in_cart) for b in boards]
    _replace_board_list(db, plan, "cart", specs, in_cart_flags=flags)
    plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def reset_cart_to_suggested(db: Session, plan_id: int) -> PlanDetailResponse | None:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return None
    suggested = _boards_to_specs([b for b in plan.board_items if b.list_kind == "suggested"])
    _replace_board_list(db, plan, "cart", suggested)
    plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)


def regenerate_suggested_boards(db: Session, plan_id: int, apply_to_cart: bool = True) -> PlanDetailResponse | None:
    plan = _load_plan(db, plan_id)
    if plan is None:
        return None
    suggested_specs = suggest_boards(
        parts=_parts_to_specs(plan.parts),
        min_board_length_ft=plan.min_board_length_ft,
        max_board_length_ft=plan.max_board_length_ft,
        min_end_waste_in=plan.min_end_waste_in,
        kerf_in=plan.kerf_in,
    )
    _replace_board_list(db, plan, "suggested", suggested_specs)
    if apply_to_cart:
        _replace_board_list(db, plan, "cart", suggested_specs)
    plan.updated_at = datetime.now(UTC)
    db.commit()
    loaded = _load_plan(db, plan_id)
    assert loaded is not None
    return serialize_plan_detail(loaded)
