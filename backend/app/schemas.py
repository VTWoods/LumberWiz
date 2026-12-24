from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class SettingsResponse(BaseModel):
    default_min_board_ft: int
    default_max_board_ft: int
    default_min_end_waste_in: float
    default_kerf_in: float


class SettingsUpdate(BaseModel):
    default_min_board_ft: int | None = Field(default=None, ge=4, le=20)
    default_max_board_ft: int | None = Field(default=None, ge=4, le=24)
    default_min_end_waste_in: float | None = Field(default=None, ge=0.0, le=24.0)
    default_kerf_in: float | None = Field(default=None, ge=0.0, le=0.5)


class LumberSizeOption(BaseModel):
    nominal_size: str
    nominal_thickness: str
    actual_thickness_in: float
    actual_width_in: float


class PartInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    group_name: str = Field(default="General", max_length=120)
    nominal_thickness: str = Field(default="1x", max_length=16)
    material: str = Field(default="General", max_length=100)
    width_in: float = Field(gt=0, le=120)
    length_in: float = Field(gt=0, le=288)
    qty: int = Field(default=1, ge=1, le=200)
    can_glue_up: bool = False
    notes: str = ""
    is_cut: bool = False
    sort_order: int = 0

    @field_validator("material", "group_name", mode="before")
    @classmethod
    def _default_non_empty(cls, v: str | None) -> str:
        if v is None or not str(v).strip():
            return "General"
        return str(v).strip()


class PartUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    group_name: str | None = Field(default=None, max_length=120)
    nominal_thickness: str | None = Field(default=None, max_length=16)
    material: str | None = Field(default=None, max_length=100)
    width_in: float | None = Field(default=None, gt=0, le=120)
    length_in: float | None = Field(default=None, gt=0, le=288)
    qty: int | None = Field(default=None, ge=1, le=200)
    can_glue_up: bool | None = None
    notes: str | None = None
    is_cut: bool | None = None
    sort_order: int | None = None


class PartResponse(BaseModel):
    id: int
    plan_id: int
    name: str
    group_name: str
    nominal_thickness: str
    material: str
    width_in: float
    length_in: float
    qty: int
    can_glue_up: bool
    notes: str
    is_cut: bool
    sort_order: int


class StepInput(BaseModel):
    step_number: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=200)
    summary_md: str = ""
    diagram_svg: str | None = None
    is_done: bool = False


class StepUpdate(BaseModel):
    step_number: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    summary_md: str | None = None
    diagram_svg: str | None = None
    is_done: bool | None = None


class StepResponse(BaseModel):
    id: int
    plan_id: int
    step_number: int
    title: str
    summary_md: str
    diagram_svg: str | None
    image_url: str | None
    is_done: bool


class BoardItemInput(BaseModel):
    nominal_size: str = Field(min_length=2, max_length=20)
    length_ft: float = Field(gt=0, le=24)
    material: str = Field(default="General", max_length=100)
    qty: int = Field(default=1, ge=1, le=200)
    in_cart: bool = False
    sort_order: int = 0

    @field_validator("material", mode="before")
    @classmethod
    def _default_material(cls, v: str | None) -> str:
        if v is None or not str(v).strip():
            return "General"
        return str(v).strip()


class BoardItemResponse(BaseModel):
    id: int
    plan_id: int
    list_kind: Literal["suggested", "cart"]
    nominal_size: str
    nominal_thickness: str
    actual_width_in: float
    actual_thickness_in: float
    length_ft: float
    material: str
    qty: int
    in_cart: bool
    sort_order: int


class PlacedCutResponse(BaseModel):
    part_id: int | None
    part_name: str
    group_name: str
    piece_index: int
    piece_total: int
    strip_index: int | None = None
    strip_total: int | None = None
    x_in: float
    y_in: float
    length_in: float
    width_in: float
    is_ripped: bool
    is_glue_up_strip: bool


class BoardLayoutResponse(BaseModel):
    board_number: int
    nominal_size: str
    nominal_thickness: str
    material: str
    length_ft: float
    length_in: float
    actual_width_in: float
    usable_length_in: float
    used_length_in: float
    end_waste_in: float
    end_waste_pct: float
    area_waste_pct: float
    meets_end_waste_rule: bool
    unused: bool
    cuts: list[PlacedCutResponse]


class UnplacedPartResponse(BaseModel):
    part_id: int | None
    part_name: str
    nominal_thickness: str
    material: str
    piece_index: int
    width_in: float
    length_in: float
    can_glue_up: bool
    reason: str


class GroupSummaryResponse(BaseModel):
    nominal_thickness: str
    material: str
    boards_total: int
    boards_used: int
    boards_unused: int
    total_linear_ft: float
    total_board_area_sq_in: float
    total_used_area_sq_in: float
    area_waste_pct: float
    sufficient: bool


class VerificationResultResponse(BaseModel):
    sufficient: bool
    total_parts_required: int
    total_parts_placed: int
    total_boards: int
    used_boards: int
    unused_boards: int
    total_linear_ft: float
    overall_area_waste_pct: float
    min_end_waste_in: float
    kerf_in: float
    all_boards_meet_end_waste: bool
    boards: list[BoardLayoutResponse]
    unplaced_parts: list[UnplacedPartResponse]
    groups: list[GroupSummaryResponse]


class PlanCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    source_notes: str = ""
    min_board_length_ft: int | None = Field(default=None, ge=4, le=20)
    max_board_length_ft: int | None = Field(default=None, ge=4, le=24)
    min_end_waste_in: float | None = Field(default=None, ge=0.0, le=24.0)
    kerf_in: float | None = Field(default=None, ge=0.0, le=0.5)
    parts: list[PartInput] = Field(default_factory=list)
    steps: list[StepInput] = Field(default_factory=list)
    suggested_boards: list[BoardItemInput] | None = None


class PlanUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    source_notes: str | None = None
    min_board_length_ft: int | None = Field(default=None, ge=4, le=20)
    max_board_length_ft: int | None = Field(default=None, ge=4, le=24)
    min_end_waste_in: float | None = Field(default=None, ge=0.0, le=24.0)
    kerf_in: float | None = Field(default=None, ge=0.0, le=0.5)
    parts: list[PartInput] | None = None
    steps: list[StepInput] | None = None
    suggested_boards: list[BoardItemInput] | None = None
    reset_cart_to_suggested: bool = False


class CartUpdateRequest(BaseModel):
    boards: list[BoardItemInput]


class PlanSummaryResponse(BaseModel):
    id: int
    title: str
    description: str
    part_count: int
    parts_cut_count: int
    step_count: int
    steps_done_count: int
    cart_board_count: int
    cart_sufficient: bool
    updated_at: datetime


class PlanDetailResponse(BaseModel):
    id: int
    title: str
    description: str
    source_notes: str
    min_board_length_ft: int
    max_board_length_ft: int
    min_end_waste_in: float
    kerf_in: float
    created_at: datetime
    updated_at: datetime
    parts: list[PartResponse]
    steps: list[StepResponse]
    suggested_boards: list[BoardItemResponse]
    cart_boards: list[BoardItemResponse]
    verification: VerificationResultResponse
