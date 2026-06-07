"""Input validation helpers — flag ambiguous data for human review."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ValidationResult:
    valid: bool = True
    flags: list[str] = field(default_factory=list)

    def flag(self, message: str) -> None:
        self.valid = False
        self.flags.append(message)

    @property
    def needs_review(self) -> bool:
        return bool(self.flags)

    def review_summary(self) -> str:
        return "; ".join(self.flags)


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^[\d\s\-().+]{7,20}$")
_ZIP_RE = re.compile(r"^\d{5}(-\d{4})?$")


def validate_email(value: str | None) -> ValidationResult:
    r = ValidationResult()
    if not value:
        r.flag("Email is missing")
    elif not _EMAIL_RE.match(value.strip()):
        r.flag(f"Email format invalid: {value!r}")
    return r


def validate_phone(value: str | None) -> ValidationResult:
    r = ValidationResult()
    if value and not _PHONE_RE.match(value.strip()):
        r.flag(f"Phone format may be invalid: {value!r}")
    return r


def validate_address(address: str | None) -> ValidationResult:
    r = ValidationResult()
    if not address:
        r.flag("Delivery address is missing")
    elif len(address.strip()) < 10:
        r.flag("Delivery address looks too short — please verify")
    return r


def validate_order_fields(order_data: dict[str, Any]) -> ValidationResult:
    """Check an incoming order dict for review-required fields."""
    r = ValidationResult()

    if not order_data.get("customer_name"):
        r.flag("Customer name is missing")
    if not order_data.get("email"):
        r.flag("Customer email is missing")

    delivery = str(order_data.get("delivery_or_pickup", "")).upper()
    if delivery not in ("DELIVERY", "PICKUP", ""):
        r.flag(f"Delivery/pickup value unclear: {delivery!r}")
    if delivery == "DELIVERY":
        er = validate_address(order_data.get("delivery_address"))
        r.flags.extend(er.flags)

    meals = order_data.get("meals_selected")
    if not meals:
        r.flag("No meals selected")

    payment_type = order_data.get("payment_type", "")
    if not payment_type:
        r.flag("Payment type is missing")

    allergy_notes = order_data.get("allergies", "")
    if allergy_notes and allergy_notes.lower() not in ("none", "n/a", ""):
        r.flag(f"Allergen flag present — review: {allergy_notes!r}")

    if r.flags:
        r.valid = False
    return r
