"""Central application configuration loaded from .env."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ── App mode ─────────────────────────────────────
    safe_mode: bool = True
    dry_run: bool = True
    log_level: str = "INFO"
    app_env: Literal["development", "staging", "production"] = "development"

    # ── Database ─────────────────────────────────────
    database_url: str = "sqlite:///data/loaded_plate.db"
    backup_dir: Path = Path("data/backups")

    # ── Google Sheets ─────────────────────────────────
    google_service_account_json: Path | None = None
    google_client_secret_json: Path | None = None
    google_token_json: Path | None = None
    orders_sheet_id: str = ""
    mileage_sheet_id: str = ""
    cost_tax_sheet_id: str = ""
    orders_worksheet: str = "Orders"
    mileage_worksheet: str = "Mileage"
    cost_tax_worksheet: str = "CostTracking"

    # ── Gmail ─────────────────────────────────────────
    gmail_account: str = ""

    # ── Routing ───────────────────────────────────────
    routing_provider: Literal["google_maps", "openrouteservice", "manual"] = "manual"
    google_maps_api_key: str = ""
    openrouteservice_api_key: str = ""
    route_default_start_address: str = ""
    route_default_end_address: str = ""

    # ── Linear ────────────────────────────────────────
    linear_api_key: str = ""
    linear_team_id: str = ""
    linear_project_id: str = ""
    linear_default_assignee_id: str = ""
    linear_auto_create_issues: bool = False

    # ── Business ─────────────────────────────────────
    business_name: str = "The Loaded Plate"
    owner_name: str = ""
    owner_email: str = ""
    irs_mileage_rate: float = 0.67
    sales_tax_rate: float = 0.08
    target_margin: float = 0.35

    # ── Labels ────────────────────────────────────────
    label_customer_privacy: Literal["full_name", "initials"] = "initials"
    label_size: str = "avery_5163"
    label_include_storage_notes: bool = True

    # ── Notifications ─────────────────────────────────
    auto_send_emails: bool = False
    auto_create_linear_issues: bool = False

    # ── Capacity ──────────────────────────────────────
    max_meals_per_week: int = 150
    max_orders_per_delivery_day: int = 30
    max_delivery_stops_per_day: int = 20
    capacity_warning_threshold: float = 0.80

    @field_validator("backup_dir", mode="before")
    @classmethod
    def _make_backup_dir(cls, v: str | Path) -> Path:
        p = Path(v)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def google_credentials_configured(self) -> bool:
        return bool(
            self.google_service_account_json
            or (self.google_client_secret_json and self.google_token_json)
        )

    @property
    def linear_configured(self) -> bool:
        return bool(self.linear_api_key and self.linear_team_id)

    @property
    def routing_configured(self) -> bool:
        if self.routing_provider == "google_maps":
            return bool(self.google_maps_api_key)
        if self.routing_provider == "openrouteservice":
            return bool(self.openrouteservice_api_key)
        return True  # manual always available

    def assert_not_safe_mode(self, operation: str) -> None:
        """Raise if safe mode is on and an external write is attempted."""
        if self.safe_mode:
            raise PermissionError(
                f"SAFE MODE is ON — '{operation}' blocked. "
                "Set SAFE_MODE=false in .env to enable external writes."
            )


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    """Force reload — useful in tests."""
    global _settings
    _settings = None
