from __future__ import annotations

import asyncio
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from ..config import settings
from ..database import SessionLocal
from ..schemas import BoardItemInput, PartInput, PlanCreate, PlanUpdate, StepInput
from .plan_service import (
    create_plan as svc_create_plan,
    delete_plan as svc_delete_plan,
    get_plan_detail as svc_get_plan_detail,
    list_plans as svc_list_plans,
    replace_cart_boards as svc_replace_cart_boards,
    update_plan as svc_update_plan,
    verify_plan_cart,
    _load_plan,
    _normalize_board_inputs,
)


def _plan_url(plan_id: int) -> str | None:
    if not settings.public_url:
        return None
    return f"{settings.public_url}/?plan={plan_id}"


def build_transport_security_settings(allowed_hosts: list[str] | None = None) -> TransportSecuritySettings:
    hosts = [
        "127.0.0.1:*",
        "localhost:*",
        "[::1]:*",
        "127.0.0.1",
        "localhost",
    ]
    extra = allowed_hosts if allowed_hosts is not None else settings.mcp_allowed_hosts
    for host in extra:
        cleaned = host.strip()
        if cleaned and cleaned not in hosts:
            hosts.append(cleaned)
            if ":" not in cleaned:
                hosts.append(f"{cleaned}:*")
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,
    )


def create_lumberwiz_mcp_server() -> MCPServer:
    server = MCPServer(
        name="LumberWiz",
        instructions=(
            "LumberWiz manages dimensional woodworking plans (1x2-1x12, 2x2-2x12, 4x4-4x6), "
            "parts lists with edge-glued panels and ripping, assembly steps with inline SVG diagrams, "
            "and a deterministic lumberyard board verifier enforcing >= 2 inches end waste per board "
            "and 1/8 inch saw kerf. Default suggested board lengths are 10 to 14 feet."
        ),
    )

    def _list_plans_sync() -> dict[str, Any]:
        with SessionLocal() as db:
            plans = svc_list_plans(db)
            return {
                "plans": [p.model_dump(mode="json") for p in plans],
                "count": len(plans),
            }

    @server.tool(
        name="list_plans",
        description="List all woodworking plans stored in LumberWiz with part counts, step progress, and lumber cart sufficiency.",
    )
    async def list_plans() -> dict[str, Any]:
        return await asyncio.to_thread(_list_plans_sync)

    def _get_plan_sync(plan_id: int) -> dict[str, Any]:
        with SessionLocal() as db:
            detail = svc_get_plan_detail(db, plan_id)
            if detail is None:
                return {"error": f"Plan {plan_id} not found."}
            data = detail.model_dump(mode="json")
            url = _plan_url(plan_id)
            if url:
                data["url"] = url
            return data

    @server.tool(
        name="get_plan",
        description="Fetch a full woodworking plan by ID, including parts, steps, SVG diagrams, suggested/cart boards, and cut-list verification.",
    )
    async def get_plan(plan_id: int) -> dict[str, Any]:
        return await asyncio.to_thread(_get_plan_sync, plan_id)

    def _create_plan_sync(
        title: str,
        parts: list[dict[str, Any]],
        steps: list[dict[str, Any]],
        description: str = "",
        source_notes: str = "",
        suggested_boards: list[dict[str, Any]] | None = None,
        min_board_length_ft: int = 10,
        max_board_length_ft: int = 14,
        min_end_waste_in: float = 2.0,
        kerf_in: float = 0.125,
    ) -> dict[str, Any]:
        payload = PlanCreate(
            title=title,
            description=description,
            source_notes=source_notes,
            min_board_length_ft=min_board_length_ft,
            max_board_length_ft=max_board_length_ft,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
            parts=[PartInput.model_validate(p) for p in parts],
            steps=[StepInput.model_validate(s) for s in steps],
            suggested_boards=(
                [BoardItemInput.model_validate(b) for b in suggested_boards]
                if suggested_boards is not None
                else None
            ),
        )
        with SessionLocal() as db:
            detail = svc_create_plan(db, payload)
            data = detail.model_dump(mode="json")
            url = _plan_url(detail.id)
            if url:
                data["url"] = url
            return data

    @server.tool(
        name="create_plan",
        description=(
            "Create a new woodworking plan in LumberWiz. Provide title, parts (each with name, group_name, "
            "nominal_thickness '1x'|'2x'|'4x', material, width_in across grain, length_in along grain, qty, "
            "can_glue_up true for wide panels/lids), and steps (step_number, title, summary_md, and inline diagram_svg). "
            "Omit suggested_boards to automatically compute the lowest-waste 10'-14' dimensional board list with >=2\" end waste."
        ),
    )
    async def create_plan(
        title: str,
        parts: list[dict[str, Any]],
        steps: list[dict[str, Any]],
        description: str = "",
        source_notes: str = "",
        suggested_boards: list[dict[str, Any]] | None = None,
        min_board_length_ft: int = 10,
        max_board_length_ft: int = 14,
        min_end_waste_in: float = 2.0,
        kerf_in: float = 0.125,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(
            _create_plan_sync,
            title=title,
            parts=parts,
            steps=steps,
            description=description,
            source_notes=source_notes,
            suggested_boards=suggested_boards,
            min_board_length_ft=min_board_length_ft,
            max_board_length_ft=max_board_length_ft,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
        )

    def _update_plan_sync(
        plan_id: int,
        title: str | None = None,
        description: str | None = None,
        source_notes: str | None = None,
        parts: list[dict[str, Any]] | None = None,
        steps: list[dict[str, Any]] | None = None,
        suggested_boards: list[dict[str, Any]] | None = None,
        reset_cart_to_suggested: bool = False,
        min_board_length_ft: int | None = None,
        max_board_length_ft: int | None = None,
        min_end_waste_in: float | None = None,
        kerf_in: float | None = None,
    ) -> dict[str, Any]:
        payload = PlanUpdate(
            title=title,
            description=description,
            source_notes=source_notes,
            min_board_length_ft=min_board_length_ft,
            max_board_length_ft=max_board_length_ft,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
            parts=[PartInput.model_validate(p) for p in parts] if parts is not None else None,
            steps=[StepInput.model_validate(s) for s in steps] if steps is not None else None,
            suggested_boards=(
                [BoardItemInput.model_validate(b) for b in suggested_boards]
                if suggested_boards is not None
                else None
            ),
            reset_cart_to_suggested=reset_cart_to_suggested,
        )
        with SessionLocal() as db:
            detail = svc_update_plan(db, plan_id, payload)
            if detail is None:
                return {"error": f"Plan {plan_id} not found."}
            data = detail.model_dump(mode="json")
            url = _plan_url(plan_id)
            if url:
                data["url"] = url
            return data

    @server.tool(
        name="update_plan",
        description="Update an existing plan's metadata, parts, steps/diagrams, cutting rules, or suggested boards.",
    )
    async def update_plan(
        plan_id: int,
        title: str | None = None,
        description: str | None = None,
        source_notes: str | None = None,
        parts: list[dict[str, Any]] | None = None,
        steps: list[dict[str, Any]] | None = None,
        suggested_boards: list[dict[str, Any]] | None = None,
        reset_cart_to_suggested: bool = False,
        min_board_length_ft: int | None = None,
        max_board_length_ft: int | None = None,
        min_end_waste_in: float | None = None,
        kerf_in: float | None = None,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(
            _update_plan_sync,
            plan_id=plan_id,
            title=title,
            description=description,
            source_notes=source_notes,
            parts=parts,
            steps=steps,
            suggested_boards=suggested_boards,
            reset_cart_to_suggested=reset_cart_to_suggested,
            min_board_length_ft=min_board_length_ft,
            max_board_length_ft=max_board_length_ft,
            min_end_waste_in=min_end_waste_in,
            kerf_in=kerf_in,
        )

    def _recalculate_plan_sync(
        plan_id: int,
        cart_boards: list[dict[str, Any]] | None = None,
        save_cart: bool = False,
    ) -> dict[str, Any]:
        with SessionLocal() as db:
            if cart_boards is not None and save_cart:
                detail = svc_replace_cart_boards(
                    db,
                    plan_id,
                    [BoardItemInput.model_validate(b) for b in cart_boards],
                )
                if detail is None:
                    return {"error": f"Plan {plan_id} not found."}
                return detail.verification.model_dump(mode="json")

            plan = _load_plan(db, plan_id)
            if plan is None:
                return {"error": f"Plan {plan_id} not found."}
            override = (
                _normalize_board_inputs([BoardItemInput.model_validate(b) for b in cart_boards])
                if cart_boards is not None
                else None
            )
            verification = verify_plan_cart(plan, override_boards=override)
            return verification.model_dump(mode="json")

    @server.tool(
        name="recalculate_plan",
        description=(
            "Run the deterministic cut-list and panel glue-up verifier for a plan against its current cart "
            "or a custom list of candidate boards (set save_cart=True to persist the board list)."
        ),
    )
    async def recalculate_plan(
        plan_id: int,
        cart_boards: list[dict[str, Any]] | None = None,
        save_cart: bool = False,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(
            _recalculate_plan_sync,
            plan_id=plan_id,
            cart_boards=cart_boards,
            save_cart=save_cart,
        )

    def _delete_plan_sync(plan_id: int) -> dict[str, Any]:
        with SessionLocal() as db:
            deleted = svc_delete_plan(db, plan_id)
            return {"deleted": deleted, "plan_id": plan_id}

    @server.tool(
        name="delete_plan",
        description="Delete a woodworking plan by ID.",
    )
    async def delete_plan(plan_id: int) -> dict[str, Any]:
        return await asyncio.to_thread(_delete_plan_sync, plan_id)

    return server


def build_mcp_http_app(allowed_hosts: list[str] | None = None) -> tuple[Any, Any]:
    """Build the stateless Streamable HTTP MCP ASGI app mounted at /mcp."""
    mcp_server = create_lumberwiz_mcp_server()
    raw_app = mcp_server.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        transport_security=build_transport_security_settings(allowed_hosts),
    )
    return raw_app, raw_app
