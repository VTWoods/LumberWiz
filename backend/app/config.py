from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_list(name: str) -> list[str]:
    raw = os.getenv(name, "")
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass
class Settings:
    data_dir: Path = field(
        default_factory=lambda: Path(
            os.getenv("LUMBERWIZ_DATA_DIR", str(Path(__file__).resolve().parent.parent / "data"))
        )
    )
    frontend_dist_dir: Path = field(
        default_factory=lambda: Path(
            os.getenv(
                "FRONTEND_DIST_DIR",
                str(Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"),
            )
        )
    )
    default_min_board_ft: int = field(
        default_factory=lambda: _env_int("LUMBERWIZ_DEFAULT_MIN_BOARD_FT", 10)
    )
    default_max_board_ft: int = field(
        default_factory=lambda: _env_int("LUMBERWIZ_DEFAULT_MAX_BOARD_FT", 14)
    )
    default_min_end_waste_in: float = field(
        default_factory=lambda: _env_float("LUMBERWIZ_DEFAULT_MIN_END_WASTE_IN", 2.0)
    )
    default_kerf_in: float = field(
        default_factory=lambda: _env_float("LUMBERWIZ_DEFAULT_KERF_IN", 0.125)
    )
    public_url: str = field(
        default_factory=lambda: os.getenv("LUMBERWIZ_PUBLIC_URL", "").rstrip("/")
    )
    mcp_allowed_hosts: list[str] = field(default_factory=lambda: _env_list("MCP_ALLOWED_HOSTS"))
    cors_origins: list[str] = field(
        default_factory=lambda: _env_list("LUMBERWIZ_CORS_ORIGINS")
        or ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "lumberwiz.db"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"


settings = Settings()
