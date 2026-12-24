from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .schemas import (
    CartUpdateRequest,
    LumberSizeOption,
    PartInput,
    PartUpdate,
    PlanCreate,
    PlanDetailResponse,
    PlanSummaryResponse,
    PlanUpdate,
    SettingsResponse,
    SettingsUpdate,
    StepUpdate,
    VerificationResultResponse,
)
from .services.lumber_catalog import list_catalog
from .services.mcp_server import build_mcp_http_app
from .services.plan_service import (
    _load_plan,
    _normalize_board_inputs,
    add_part,
    create_plan,
    delete_part,
    delete_plan,
    get_or_create_settings,
    get_plan_detail,
    list_plans,
    regenerate_suggested_boards,
    replace_cart_boards,
    reset_cart_to_suggested,
    serialize_settings,
    set_step_image,
    update_part,
    update_plan,
    update_settings,
    update_step,
    verify_plan_cart,
)

logger = logging.getLogger("lumberwiz")

_ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
_MAX_UPLOAD_BYTES = 10 * 1024 * 1024

_mcp_holder: dict[str, Any] = {"app": None}


class MCPPathDispatchMiddleware:
    """Route /mcp and /mcp/ directly to the embedded Streamable HTTP MCP ASGI app."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") == "http":
            path = scope.get("path", "")
            if path in ("/mcp", "/mcp/"):
                active_mcp = _mcp_holder.get("app")
                if active_mcp is not None:
                    if path == "/mcp/":
                        scope = dict(scope)
                        scope["path"] = "/mcp"
                        if scope.get("raw_path") == b"/mcp/":
                            scope["raw_path"] = b"/mcp"
                    await active_mcp(scope, receive, send)
                    return
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        get_or_create_settings(db)

    mcp_asgi, mcp_raw = build_mcp_http_app()
    _mcp_holder["app"] = mcp_asgi
    async with mcp_raw.router.lifespan_context(mcp_raw):
        try:
            yield
        finally:
            _mcp_holder["app"] = None


app = FastAPI(
    title="LumberWiz",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(MCPPathDispatchMiddleware)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "lumberwiz"}


@app.get("/api/catalog", response_model=list[LumberSizeOption])
def get_catalog() -> list[LumberSizeOption]:
    return [
        LumberSizeOption(
            nominal_size=item.nominal_size,
            nominal_thickness=item.nominal_thickness,
            actual_thickness_in=item.actual_thickness_in,
            actual_width_in=item.actual_width_in,
        )
        for item in list_catalog()
    ]


@app.get("/api/settings", response_model=SettingsResponse)
def api_get_settings(db: Session = Depends(get_db)) -> SettingsResponse:
    return serialize_settings(get_or_create_settings(db))


@app.put("/api/settings", response_model=SettingsResponse)
def api_update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
) -> SettingsResponse:
    try:
        return update_settings(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/plans", response_model=list[PlanSummaryResponse])
def api_list_plans(db: Session = Depends(get_db)) -> list[PlanSummaryResponse]:
    return list_plans(db)


@app.post("/api/plans", response_model=PlanDetailResponse, status_code=201)
def api_create_plan(
    payload: PlanCreate,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    try:
        return create_plan(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/plans/{plan_id}", response_model=PlanDetailResponse)
def api_get_plan(plan_id: int, db: Session = Depends(get_db)) -> PlanDetailResponse:
    detail = get_plan_detail(db, plan_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return detail


@app.put("/api/plans/{plan_id}", response_model=PlanDetailResponse)
def api_update_plan(
    plan_id: int,
    payload: PlanUpdate,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    try:
        detail = update_plan(db, plan_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return detail


@app.delete("/api/plans/{plan_id}")
def api_delete_plan(plan_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    deleted = delete_plan(db, plan_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return {"deleted": True}


@app.post("/api/plans/{plan_id}/parts", response_model=PlanDetailResponse, status_code=201)
def api_add_part(
    plan_id: int,
    payload: PartInput,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    try:
        detail = add_part(db, plan_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return detail


@app.patch("/api/plans/{plan_id}/parts/{part_id}", response_model=PlanDetailResponse)
def api_update_part(
    plan_id: int,
    part_id: int,
    payload: PartUpdate,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    try:
        detail = update_part(db, plan_id, part_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=404, detail="Part not found.")
    return detail


@app.delete("/api/plans/{plan_id}/parts/{part_id}", response_model=PlanDetailResponse)
def api_delete_part(
    plan_id: int,
    part_id: int,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    detail = delete_part(db, plan_id, part_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Part not found.")
    return detail


@app.patch("/api/plans/{plan_id}/steps/{step_id}", response_model=PlanDetailResponse)
def api_update_step(
    plan_id: int,
    step_id: int,
    payload: StepUpdate,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    try:
        detail = update_step(db, plan_id, step_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=404, detail="Step not found.")
    return detail


@app.post("/api/plans/{plan_id}/steps/{step_id}/image", response_model=PlanDetailResponse)
async def api_upload_step_image(
    plan_id: int,
    step_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in _ALLOWED_IMAGE_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image type '{ext}'. Allowed: {', '.join(sorted(_ALLOWED_IMAGE_EXTS))}.",
        )
    content = await file.read()
    if len(content) > _MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Image exceeds 10 MB limit.")

    filename = f"plan{plan_id}_step{step_id}_{uuid.uuid4().hex[:10]}{ext}"
    target = settings.uploads_dir / filename
    target.write_bytes(content)

    detail = set_step_image(db, plan_id, step_id, filename)
    if detail is None:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=404, detail="Step not found.")
    return detail


@app.delete("/api/plans/{plan_id}/steps/{step_id}/image", response_model=PlanDetailResponse)
def api_delete_step_image(
    plan_id: int,
    step_id: int,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    detail = set_step_image(db, plan_id, step_id, None)
    if detail is None:
        raise HTTPException(status_code=404, detail="Step not found.")
    return detail


@app.put("/api/plans/{plan_id}/cart", response_model=PlanDetailResponse)
def api_replace_cart(
    plan_id: int,
    payload: CartUpdateRequest,
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    try:
        detail = replace_cart_boards(db, plan_id, payload.boards)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return detail


@app.post("/api/plans/{plan_id}/cart/reset", response_model=PlanDetailResponse)
def api_reset_cart(plan_id: int, db: Session = Depends(get_db)) -> PlanDetailResponse:
    detail = reset_cart_to_suggested(db, plan_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return detail


@app.post("/api/plans/{plan_id}/suggest", response_model=PlanDetailResponse)
def api_regenerate_suggested(
    plan_id: int,
    apply_to_cart: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> PlanDetailResponse:
    detail = regenerate_suggested_boards(db, plan_id, apply_to_cart=apply_to_cart)
    if detail is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return detail


@app.post("/api/plans/{plan_id}/verify", response_model=VerificationResultResponse)
def api_verify_cart(
    plan_id: int,
    payload: CartUpdateRequest,
    db: Session = Depends(get_db),
) -> VerificationResultResponse:
    plan = _load_plan(db, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    try:
        specs = _normalize_board_inputs(payload.boards)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return verify_plan_cart(plan, override_boards=specs)


# Serve uploaded step images
settings.uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.uploads_dir)), name="uploads")

# Serve built React PWA bundle when present
_frontend_dir = settings.frontend_dist_dir
if _frontend_dir.exists() and (_frontend_dir / "index.html").exists():
    assets_dir = _frontend_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/") or full_path == "api" or full_path.startswith("uploads/"):
            raise HTTPException(status_code=404, detail="Not found.")
        candidate = (_frontend_dir / full_path).resolve()
        if full_path and candidate.is_file() and _frontend_dir.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(_frontend_dir / "index.html")
