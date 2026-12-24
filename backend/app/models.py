from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class AppSettings(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    default_min_board_ft: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    default_max_board_ft: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    default_min_end_waste_in: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    default_kerf_in: Mapped[float] = mapped_column(Float, default=0.125, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    min_board_length_ft: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    max_board_length_ft: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    min_end_waste_in: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    kerf_in: Mapped[float] = mapped_column(Float, default=0.125, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    parts: Mapped[list[Part]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="Part.sort_order, Part.id",
    )
    steps: Mapped[list[Step]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="Step.step_number, Step.id",
    )
    board_items: Mapped[list[BoardItem]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="BoardItem.sort_order, BoardItem.id",
    )


class Part(Base):
    __tablename__ = "parts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    group_name: Mapped[str] = mapped_column(String(120), default="General", nullable=False)
    nominal_thickness: Mapped[str] = mapped_column(String(16), default="1x", nullable=False)
    material: Mapped[str] = mapped_column(String(100), default="General", nullable=False)
    width_in: Mapped[float] = mapped_column(Float, nullable=False)
    length_in: Mapped[float] = mapped_column(Float, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    can_glue_up: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_cut: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    plan: Mapped[Plan] = relationship(back_populates="parts")


class Step(Base):
    __tablename__ = "steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary_md: Mapped[str] = mapped_column(Text, default="", nullable=False)
    diagram_svg: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    plan: Mapped[Plan] = relationship(back_populates="steps")


class BoardItem(Base):
    __tablename__ = "board_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    list_kind: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    nominal_size: Mapped[str] = mapped_column(String(20), nullable=False)
    length_ft: Mapped[float] = mapped_column(Float, nullable=False)
    material: Mapped[str] = mapped_column(String(100), default="General", nullable=False)
    qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    in_cart: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    plan: Mapped[Plan] = relationship(back_populates="board_items")
