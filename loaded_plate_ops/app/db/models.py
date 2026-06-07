"""SQLAlchemy ORM models for Loaded Plate Ops.

All tables include created_at / updated_at timestamps.
Records are NEVER deleted — use status fields to deactivate.
"""

from __future__ import annotations

import enum
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    JSON, Boolean, Date, DateTime, Enum, Float, ForeignKey,
    Integer, String, Text, func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# ─────────────────────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────────────────────

class OrderStatus(str, enum.Enum):
    NEW = "NEW"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAID = "PAID"
    SCHEDULED = "SCHEDULED"
    COOKING = "COOKING"
    COOKED = "COOKED"
    PACKING = "PACKING"
    PACKED = "PACKED"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    ISSUE = "ISSUE"


class PaymentStatus(str, enum.Enum):
    UNPAID = "UNPAID"
    PENDING = "PENDING"
    PAID = "PAID"
    PARTIAL = "PARTIAL"
    REFUNDED = "REFUNDED"
    COMPED = "COMPED"
    OVERDUE = "OVERDUE"


class CommunicationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    SENT = "SENT"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class CommunicationType(str, enum.Enum):
    ORDER_RECEIVED = "ORDER_RECEIVED"
    PAYMENT_LINK = "PAYMENT_LINK"
    PAYMENT_REMINDER = "PAYMENT_REMINDER"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"
    ORDER_APPROVED = "ORDER_APPROVED"
    ORDER_CHANGE = "ORDER_CHANGE"
    CUTOFF_REMINDER = "CUTOFF_REMINDER"
    MENU_REMINDER = "MENU_REMINDER"
    DELIVERY_REMINDER = "DELIVERY_REMINDER"
    PICKUP_REMINDER = "PICKUP_REMINDER"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERY_COMPLETED = "DELIVERY_COMPLETED"
    FAILED_DELIVERY = "FAILED_DELIVERY"
    REFUND = "REFUND"
    CREDIT = "CREDIT"
    COMPED_MEAL = "COMPED_MEAL"
    COMPLAINT_FOLLOWUP = "COMPLAINT_FOLLOWUP"
    CUSTOM_NOTE = "CUSTOM_NOTE"


class RouteType(str, enum.Enum):
    DELIVERY = "DELIVERY"
    GROCERY = "GROCERY"
    SUPPLY_PICKUP = "SUPPLY_PICKUP"
    BUSINESS_ERRAND = "BUSINESS_ERRAND"
    OTHER = "OTHER"


class RouteStatus(str, enum.Enum):
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class StopStatus(str, enum.Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"
    RESCHEDULED = "RESCHEDULED"


class MileageSource(str, enum.Enum):
    ROUTE_API = "ROUTE_API"
    ODOMETER = "ODOMETER"
    MANUAL_ENTRY = "MANUAL_ENTRY"


class MileageStatus(str, enum.Enum):
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"


class LabelStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    READY = "READY"
    PRINTED = "PRINTED"
    NEEDS_REPRINT = "NEEDS_REPRINT"
    VOID = "VOID"


class CapacityStatus(str, enum.Enum):
    OPEN = "OPEN"
    NEAR_LIMIT = "NEAR_LIMIT"
    SOLD_OUT = "SOLD_OUT"
    CLOSED = "CLOSED"
    PAUSED = "PAUSED"


class AdjustmentType(str, enum.Enum):
    REFUND = "REFUND"
    PARTIAL_REFUND = "PARTIAL_REFUND"
    CREDIT = "CREDIT"
    REPLACEMENT_MEAL = "REPLACEMENT_MEAL"
    COMPED_MEAL = "COMPED_MEAL"
    DISCOUNT = "DISCOUNT"
    OTHER = "OTHER"


class ForecastType(str, enum.Enum):
    MEAL_DEMAND = "MEAL_DEMAND"
    INGREDIENT_USAGE = "INGREDIENT_USAGE"
    PACKAGING_USAGE = "PACKAGING_USAGE"
    DELIVERY_VOLUME = "DELIVERY_VOLUME"
    REVENUE = "REVENUE"
    OTHER = "OTHER"


class SyncStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class BackupStatus(str, enum.Enum):
    IN_PROGRESS = "IN_PROGRESS"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class ApprovalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class GroceryRunStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    SHOPPING = "SHOPPING"
    COMPLETED = "COMPLETED"


class TaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    SKIPPED = "SKIPPED"
    BLOCKED = "BLOCKED"


# ─────────────────────────────────────────────────────────────
# Mixin
# ─────────────────────────────────────────────────────────────

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


# ─────────────────────────────────────────────────────────────
# Customer
# ─────────────────────────────────────────────────────────────

class Customer(TimestampMixin, Base):
    __tablename__ = "customers"

    customer_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    default_delivery_address: Mapped[Optional[str]] = mapped_column(Text)
    delivery_notes: Mapped[Optional[str]] = mapped_column(Text)
    pickup_preference: Mapped[Optional[str]] = mapped_column(String(100))
    dietary_notes: Mapped[Optional[str]] = mapped_column(Text)
    allergies: Mapped[Optional[str]] = mapped_column(Text)
    customer_status: Mapped[str] = mapped_column(String(50), default="ACTIVE")

    orders: Mapped[list["Order"]] = relationship("Order", back_populates="customer")
    communications: Mapped[list["CustomerCommunication"]] = relationship(
        "CustomerCommunication", back_populates="customer"
    )


# ─────────────────────────────────────────────────────────────
# Order
# ─────────────────────────────────────────────────────────────

class Order(TimestampMixin, Base):
    __tablename__ = "orders"

    order_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    website_order_id: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    google_sheet_row_id: Mapped[Optional[str]] = mapped_column(String(100))
    gmail_message_id: Mapped[Optional[str]] = mapped_column(String(200))
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    order_date: Mapped[Optional[date]] = mapped_column(Date)
    requested_delivery_date: Mapped[Optional[date]] = mapped_column(Date)
    delivery_or_pickup: Mapped[str] = mapped_column(String(20), default="DELIVERY")
    delivery_address: Mapped[Optional[str]] = mapped_column(Text)
    county: Mapped[Optional[str]] = mapped_column(String(100))
    delivery_day: Mapped[Optional[str]] = mapped_column(String(20))
    order_status: Mapped[str] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.NEW.value
    )
    payment_status: Mapped[str] = mapped_column(
        Enum(PaymentStatus), default=PaymentStatus.UNPAID.value
    )
    payment_type: Mapped[Optional[str]] = mapped_column(String(50))
    payment_link: Mapped[Optional[str]] = mapped_column(Text)
    sales_tax_amount: Mapped[Optional[float]] = mapped_column(Float)
    order_subtotal: Mapped[Optional[float]] = mapped_column(Float)
    order_total: Mapped[Optional[float]] = mapped_column(Float)
    customer_notes: Mapped[Optional[str]] = mapped_column(Text)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text)
    needs_review_reason: Mapped[Optional[str]] = mapped_column(Text)
    order_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    locked_reason: Mapped[Optional[str]] = mapped_column(Text)
    locked_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    customer: Mapped[Optional["Customer"]] = relationship("Customer", back_populates="orders")
    order_items: Mapped[list["OrderItem"]] = relationship("OrderItem", back_populates="order")
    payments: Mapped[list["Payment"]] = relationship("Payment", back_populates="order")
    communications: Mapped[list["CustomerCommunication"]] = relationship(
        "CustomerCommunication", back_populates="order"
    )
    changes: Mapped[list["OrderChangeHistory"]] = relationship(
        "OrderChangeHistory", back_populates="order"
    )
    packing_record: Mapped[Optional["PackingRecord"]] = relationship(
        "PackingRecord", back_populates="order", uselist=False
    )


# ─────────────────────────────────────────────────────────────
# Order Item
# ─────────────────────────────────────────────────────────────

class OrderItem(Base):
    __tablename__ = "order_items"

    order_item_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.order_id"), nullable=False)
    recipe_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recipes.recipe_id"))
    meal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    calorie_size: Mapped[Optional[str]] = mapped_column(String(50))
    macro_request: Mapped[Optional[str]] = mapped_column(Text)
    sauce_options: Mapped[Optional[str]] = mapped_column(Text)
    spice_level: Mapped[Optional[str]] = mapped_column(String(50))
    substitutions: Mapped[Optional[str]] = mapped_column(Text)
    allergen_flags: Mapped[Optional[str]] = mapped_column(Text)
    label_notes: Mapped[Optional[str]] = mapped_column(Text)
    packing_notes: Mapped[Optional[str]] = mapped_column(Text)

    order: Mapped["Order"] = relationship("Order", back_populates="order_items")
    recipe: Mapped[Optional["Recipe"]] = relationship("Recipe")
    labels: Mapped[list["Label"]] = relationship("Label", back_populates="order_item")


# ─────────────────────────────────────────────────────────────
# Payment
# ─────────────────────────────────────────────────────────────

class Payment(TimestampMixin, Base):
    __tablename__ = "payments"

    payment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.order_id"), nullable=False)
    payment_status: Mapped[str] = mapped_column(Enum(PaymentStatus), default=PaymentStatus.UNPAID.value)
    payment_type: Mapped[Optional[str]] = mapped_column(String(50))
    payment_link: Mapped[Optional[str]] = mapped_column(Text)
    amount_due: Mapped[Optional[float]] = mapped_column(Float)
    amount_paid: Mapped[Optional[float]] = mapped_column(Float)
    confirmation_source: Mapped[Optional[str]] = mapped_column(String(100))
    confirmation_date: Mapped[Optional[date]] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    order: Mapped["Order"] = relationship("Order", back_populates="payments")


# ─────────────────────────────────────────────────────────────
# Customer Communication
# ─────────────────────────────────────────────────────────────

class CustomerCommunication(TimestampMixin, Base):
    __tablename__ = "customer_communications"

    communication_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.order_id"))
    communication_type: Mapped[str] = mapped_column(Enum(CommunicationType))
    channel: Mapped[str] = mapped_column(String(50), default="email")
    recipient: Mapped[Optional[str]] = mapped_column(String(200))
    subject: Mapped[Optional[str]] = mapped_column(String(500))
    message_body: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Enum(CommunicationStatus), default=CommunicationStatus.DRAFT.value)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    approved_by: Mapped[Optional[str]] = mapped_column(String(100))
    failure_reason: Mapped[Optional[str]] = mapped_column(Text)
    gmail_message_id: Mapped[Optional[str]] = mapped_column(String(200))
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    customer: Mapped[Optional["Customer"]] = relationship("Customer", back_populates="communications")
    order: Mapped[Optional["Order"]] = relationship("Order", back_populates="communications")


# ─────────────────────────────────────────────────────────────
# Recipe
# ─────────────────────────────────────────────────────────────

class Recipe(TimestampMixin, Base):
    __tablename__ = "recipes"

    recipe_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    active_status: Mapped[bool] = mapped_column(Boolean, default=True)
    menu_week: Mapped[Optional[str]] = mapped_column(String(20))
    yield_servings: Mapped[int] = mapped_column(Integer, default=1)
    default_calorie_size: Mapped[Optional[str]] = mapped_column(String(50))
    supported_calorie_sizes: Mapped[Optional[str]] = mapped_column(String(200))
    allergens: Mapped[Optional[str]] = mapped_column(Text)
    prep_notes: Mapped[Optional[str]] = mapped_column(Text)
    cook_notes: Mapped[Optional[str]] = mapped_column(Text)
    assembly_notes: Mapped[Optional[str]] = mapped_column(Text)
    storage_notes: Mapped[Optional[str]] = mapped_column(Text)
    reheating_notes: Mapped[Optional[str]] = mapped_column(Text)
    label_notes: Mapped[Optional[str]] = mapped_column(Text)

    recipe_ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        "RecipeIngredient", back_populates="recipe"
    )
    menu_records: Mapped[list["WebsiteMenu"]] = relationship("WebsiteMenu", back_populates="recipe")
    capacity_records: Mapped[list["MenuCapacity"]] = relationship("MenuCapacity", back_populates="recipe")
    profitability_records: Mapped[list["MealProfitability"]] = relationship(
        "MealProfitability", back_populates="recipe"
    )


# ─────────────────────────────────────────────────────────────
# Ingredient
# ─────────────────────────────────────────────────────────────

class Ingredient(Base):
    __tablename__ = "ingredients"

    ingredient_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    inventory_unit: Mapped[Optional[str]] = mapped_column(String(50))
    purchase_unit: Mapped[Optional[str]] = mapped_column(String(50))
    conversion_factor: Mapped[Optional[float]] = mapped_column(Float)
    preferred_store: Mapped[Optional[str]] = mapped_column(String(200))
    estimated_unit_cost: Mapped[Optional[float]] = mapped_column(Float)
    sales_tax_category: Mapped[Optional[str]] = mapped_column(String(50))
    storage_type: Mapped[Optional[str]] = mapped_column(String(50))
    shelf_life_days: Mapped[Optional[int]] = mapped_column(Integer)
    allergen_flag: Mapped[Optional[str]] = mapped_column(String(200))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    recipe_ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        "RecipeIngredient", back_populates="ingredient"
    )
    inventory_items: Mapped[list["InventoryItem"]] = relationship(
        "InventoryItem", back_populates="ingredient"
    )
    inventory_lots: Mapped[list["InventoryLot"]] = relationship(
        "InventoryLot", back_populates="ingredient"
    )


# ─────────────────────────────────────────────────────────────
# Recipe Ingredient
# ─────────────────────────────────────────────────────────────

class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    recipe_ingredient_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.ingredient_id"), nullable=False)
    raw_amount_per_serving: Mapped[Optional[float]] = mapped_column(Float)
    raw_unit: Mapped[Optional[str]] = mapped_column(String(50))
    cooked_amount_per_serving: Mapped[Optional[float]] = mapped_column(Float)
    cooked_unit: Mapped[Optional[str]] = mapped_column(String(50))
    unit_conversion_notes: Mapped[Optional[str]] = mapped_column(Text)
    required_or_optional: Mapped[str] = mapped_column(String(20), default="required")
    sauce_or_spice_component: Mapped[bool] = mapped_column(Boolean, default=False)
    scaling_rule: Mapped[Optional[str]] = mapped_column(String(100))
    prep_state: Mapped[Optional[str]] = mapped_column(String(100))

    recipe: Mapped["Recipe"] = relationship("Recipe", back_populates="recipe_ingredients")
    ingredient: Mapped["Ingredient"] = relationship("Ingredient", back_populates="recipe_ingredients")


# ─────────────────────────────────────────────────────────────
# Inventory
# ─────────────────────────────────────────────────────────────

class InventoryItem(TimestampMixin, Base):
    __tablename__ = "inventory"

    inventory_item_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.ingredient_id"), nullable=False)
    current_quantity: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    par_level: Mapped[Optional[float]] = mapped_column(Float)
    reorder_threshold: Mapped[Optional[float]] = mapped_column(Float)
    storage_location: Mapped[Optional[str]] = mapped_column(String(200))
    expiration_date: Mapped[Optional[date]] = mapped_column(Date)
    best_by_date: Mapped[Optional[date]] = mapped_column(Date)
    last_counted_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    ingredient: Mapped["Ingredient"] = relationship("Ingredient", back_populates="inventory_items")


class InventoryLot(TimestampMixin, Base):
    __tablename__ = "inventory_lots"

    lot_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.ingredient_id"), nullable=False)
    lot_number: Mapped[Optional[str]] = mapped_column(String(200))
    pending_lot_number: Mapped[Optional[str]] = mapped_column(String(200))
    source_type: Mapped[Optional[str]] = mapped_column(String(50))
    purchase_date: Mapped[Optional[date]] = mapped_column(Date)
    opened_date: Mapped[Optional[date]] = mapped_column(Date)
    used_date: Mapped[Optional[date]] = mapped_column(Date)
    best_by_date: Mapped[Optional[date]] = mapped_column(Date)
    quantity_received: Mapped[Optional[float]] = mapped_column(Float)
    quantity_remaining: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    vendor: Mapped[Optional[str]] = mapped_column(String(200))
    receipt_id: Mapped[Optional[int]] = mapped_column(ForeignKey("receipts.receipt_id"))
    photo_path: Mapped[Optional[str]] = mapped_column(Text)
    package_photo_path: Mapped[Optional[str]] = mapped_column(Text)
    can_or_package_label_photo_path: Mapped[Optional[str]] = mapped_column(Text)
    ingredient_number: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    ingredient: Mapped["Ingredient"] = relationship("Ingredient", back_populates="inventory_lots")


# ─────────────────────────────────────────────────────────────
# Cooked Batch
# ─────────────────────────────────────────────────────────────

class CookedBatch(TimestampMixin, Base):
    __tablename__ = "cooked_batches"

    cooked_batch_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    batch_date: Mapped[Optional[date]] = mapped_column(Date)
    source_lot_ids: Mapped[Optional[str]] = mapped_column(Text)
    generated_lot_number: Mapped[Optional[str]] = mapped_column(String(200))
    raw_quantity_used: Mapped[Optional[float]] = mapped_column(Float)
    cooked_quantity_produced: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    cook_notes: Mapped[Optional[str]] = mapped_column(Text)
    storage_location: Mapped[Optional[str]] = mapped_column(String(200))
    best_by_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(50), default="ACTIVE")


# ─────────────────────────────────────────────────────────────
# Order Lot Usage
# ─────────────────────────────────────────────────────────────

class OrderLotUsage(Base):
    __tablename__ = "order_lot_usage"

    order_lot_usage_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.order_id"), nullable=False)
    order_item_id: Mapped[Optional[int]] = mapped_column(ForeignKey("order_items.order_item_id"))
    cooked_batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooked_batches.cooked_batch_id"))
    source_lot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inventory_lots.lot_id"))
    quantity_used: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Packaging Inventory
# ─────────────────────────────────────────────────────────────

class PackagingInventory(TimestampMixin, Base):
    __tablename__ = "packaging_inventory"

    packaging_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    current_quantity: Mapped[float] = mapped_column(Float, default=0.0)
    par_level: Mapped[Optional[float]] = mapped_column(Float)
    unit_cost: Mapped[Optional[float]] = mapped_column(Float)
    supplier: Mapped[Optional[str]] = mapped_column(String(200))
    reorder_link: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Grocery
# ─────────────────────────────────────────────────────────────

class GroceryRun(TimestampMixin, Base):
    __tablename__ = "grocery_runs"

    grocery_run_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_start_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Enum(GroceryRunStatus), default=GroceryRunStatus.DRAFT.value)
    estimated_total: Mapped[Optional[float]] = mapped_column(Float)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    items: Mapped[list["GroceryItem"]] = relationship("GroceryItem", back_populates="grocery_run")


class GroceryItem(Base):
    __tablename__ = "grocery_items"

    grocery_item_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grocery_run_id: Mapped[int] = mapped_column(ForeignKey("grocery_runs.grocery_run_id"), nullable=False)
    ingredient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ingredients.ingredient_id"))
    category: Mapped[Optional[str]] = mapped_column(String(100))
    needed_quantity: Mapped[Optional[float]] = mapped_column(Float)
    on_hand_quantity: Mapped[Optional[float]] = mapped_column(Float)
    shortage_quantity: Mapped[Optional[float]] = mapped_column(Float)
    suggested_buy_quantity: Mapped[Optional[float]] = mapped_column(Float)
    purchase_unit: Mapped[Optional[str]] = mapped_column(String(50))
    estimated_unit_cost: Mapped[Optional[float]] = mapped_column(Float)
    estimated_total_cost: Mapped[Optional[float]] = mapped_column(Float)
    preferred_store: Mapped[Optional[str]] = mapped_column(String(200))
    urgency: Mapped[Optional[str]] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50), default="NEEDED")
    notes: Mapped[Optional[str]] = mapped_column(Text)

    grocery_run: Mapped["GroceryRun"] = relationship("GroceryRun", back_populates="items")


# ─────────────────────────────────────────────────────────────
# Receipts
# ─────────────────────────────────────────────────────────────

class Receipt(TimestampMixin, Base):
    __tablename__ = "receipts"

    receipt_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor: Mapped[Optional[str]] = mapped_column(String(200))
    purchase_date: Mapped[Optional[date]] = mapped_column(Date)
    payment_method: Mapped[Optional[str]] = mapped_column(String(100))
    receipt_total: Mapped[Optional[float]] = mapped_column(Float)
    sales_tax_paid: Mapped[Optional[float]] = mapped_column(Float)
    receipt_photo_path: Mapped[Optional[str]] = mapped_column(Text)
    entered_by: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(50), default="DRAFT")
    notes: Mapped[Optional[str]] = mapped_column(Text)

    receipt_items: Mapped[list["ReceiptItem"]] = relationship("ReceiptItem", back_populates="receipt")


class ReceiptItem(Base):
    __tablename__ = "receipt_items"

    receipt_item_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("receipts.receipt_id"), nullable=False)
    ingredient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ingredients.ingredient_id"))
    packaging_id: Mapped[Optional[int]] = mapped_column(ForeignKey("packaging_inventory.packaging_id"))
    item_description: Mapped[Optional[str]] = mapped_column(String(300))
    quantity: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    item_cost: Mapped[Optional[float]] = mapped_column(Float)
    sales_tax: Mapped[Optional[float]] = mapped_column(Float)
    tax_category: Mapped[Optional[str]] = mapped_column(String(50))
    inventory_lot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("inventory_lots.lot_id"))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    receipt: Mapped["Receipt"] = relationship("Receipt", back_populates="receipt_items")


# ─────────────────────────────────────────────────────────────
# Cost Entries
# ─────────────────────────────────────────────────────────────

class CostEntry(TimestampMixin, Base):
    __tablename__ = "cost_entries"

    cost_entry_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[Optional[date]] = mapped_column(Date)
    vendor: Mapped[Optional[str]] = mapped_column(String(200))
    category: Mapped[Optional[str]] = mapped_column(String(100))
    item_description: Mapped[Optional[str]] = mapped_column(Text)
    amount: Mapped[Optional[float]] = mapped_column(Float)
    sales_tax: Mapped[Optional[float]] = mapped_column(Float)
    payment_method: Mapped[Optional[str]] = mapped_column(String(100))
    receipt_id: Mapped[Optional[int]] = mapped_column(ForeignKey("receipts.receipt_id"))
    tax_category: Mapped[Optional[str]] = mapped_column(String(50))
    estimated_or_confirmed: Mapped[str] = mapped_column(String(20), default="ESTIMATED")
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Tax / Cash Flow
# ─────────────────────────────────────────────────────────────

class TaxCashflow(TimestampMixin, Base):
    __tablename__ = "tax_cashflow"

    tax_cashflow_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period_start: Mapped[Optional[date]] = mapped_column(Date)
    period_end: Mapped[Optional[date]] = mapped_column(Date)
    sales_total: Mapped[Optional[float]] = mapped_column(Float)
    sales_tax_collected: Mapped[Optional[float]] = mapped_column(Float)
    sales_tax_due_estimate: Mapped[Optional[float]] = mapped_column(Float)
    federal_income_tax_estimate: Mapped[Optional[float]] = mapped_column(Float)
    annual_expense_withholding: Mapped[Optional[float]] = mapped_column(Float)
    quarterly_tax_estimate: Mapped[Optional[float]] = mapped_column(Float)
    confirmed_expenses: Mapped[Optional[float]] = mapped_column(Float)
    estimated_expenses: Mapped[Optional[float]] = mapped_column(Float)
    cash_flow_notes: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="DRAFT")
    reminder_date: Mapped[Optional[date]] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Delivery Routes & Stops
# ─────────────────────────────────────────────────────────────

class DeliveryRoute(TimestampMixin, Base):
    __tablename__ = "delivery_routes"

    route_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_date: Mapped[Optional[date]] = mapped_column(Date)
    route_type: Mapped[str] = mapped_column(Enum(RouteType), default=RouteType.DELIVERY.value)
    delivery_day: Mapped[Optional[str]] = mapped_column(String(20))
    county_or_zone: Mapped[Optional[str]] = mapped_column(String(100))
    driver_name: Mapped[Optional[str]] = mapped_column(String(100))
    vehicle_name: Mapped[Optional[str]] = mapped_column(String(100))
    start_location: Mapped[Optional[str]] = mapped_column(Text)
    end_location: Mapped[Optional[str]] = mapped_column(Text)
    route_status: Mapped[str] = mapped_column(Enum(RouteStatus), default=RouteStatus.PROPOSED.value)
    estimated_miles: Mapped[Optional[float]] = mapped_column(Float)
    actual_miles: Mapped[Optional[float]] = mapped_column(Float)
    estimated_drive_time_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    actual_drive_time_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    route_provider: Mapped[Optional[str]] = mapped_column(String(50))
    optimized_by_provider: Mapped[bool] = mapped_column(Boolean, default=False)
    manual_adjustments_made: Mapped[bool] = mapped_column(Boolean, default=False)
    map_link: Mapped[Optional[str]] = mapped_column(Text)
    approval_status: Mapped[str] = mapped_column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING.value)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    stops: Mapped[list["RouteStop"]] = relationship("RouteStop", back_populates="route")
    mileage_entries: Mapped[list["MileageEntry"]] = relationship("MileageEntry", back_populates="route")


class RouteStop(Base):
    __tablename__ = "route_stops"

    route_stop_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("delivery_routes.route_id"), nullable=False)
    stop_number: Mapped[int] = mapped_column(Integer, nullable=False)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.order_id"))
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    customer_name: Mapped[Optional[str]] = mapped_column(String(200))
    address: Mapped[Optional[str]] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    delivery_or_pickup: Mapped[str] = mapped_column(String(20), default="DELIVERY")
    delivery_window: Mapped[Optional[str]] = mapped_column(String(100))
    order_size: Mapped[Optional[str]] = mapped_column(String(50))
    bags_needed: Mapped[Optional[int]] = mapped_column(Integer)
    delivery_notes: Mapped[Optional[str]] = mapped_column(Text)
    gate_code_or_access_notes: Mapped[Optional[str]] = mapped_column(Text)
    parking_notes: Mapped[Optional[str]] = mapped_column(Text)
    contact_preference: Mapped[Optional[str]] = mapped_column(String(100))
    estimated_arrival_time: Mapped[Optional[str]] = mapped_column(String(20))
    actual_arrival_time: Mapped[Optional[str]] = mapped_column(String(20))
    stop_status: Mapped[str] = mapped_column(Enum(StopStatus), default=StopStatus.PENDING.value)
    proof_or_notes: Mapped[Optional[str]] = mapped_column(Text)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    route: Mapped["DeliveryRoute"] = relationship("DeliveryRoute", back_populates="stops")


# ─────────────────────────────────────────────────────────────
# Mileage
# ─────────────────────────────────────────────────────────────

class MileageEntry(TimestampMixin, Base):
    __tablename__ = "mileage_entries"

    mileage_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_id: Mapped[Optional[int]] = mapped_column(ForeignKey("delivery_routes.route_id"))
    trip_date: Mapped[Optional[date]] = mapped_column(Date)
    trip_type: Mapped[Optional[str]] = mapped_column(String(50))
    business_purpose: Mapped[Optional[str]] = mapped_column(String(300))
    driver_name: Mapped[Optional[str]] = mapped_column(String(100))
    vehicle_name: Mapped[Optional[str]] = mapped_column(String(100))
    starting_location: Mapped[Optional[str]] = mapped_column(Text)
    ending_location: Mapped[Optional[str]] = mapped_column(Text)
    odometer_start: Mapped[Optional[float]] = mapped_column(Float)
    odometer_end: Mapped[Optional[float]] = mapped_column(Float)
    estimated_miles: Mapped[Optional[float]] = mapped_column(Float)
    actual_miles: Mapped[Optional[float]] = mapped_column(Float)
    mileage_source: Mapped[str] = mapped_column(Enum(MileageSource), default=MileageSource.MANUAL_ENTRY.value)
    round_trip: Mapped[bool] = mapped_column(Boolean, default=False)
    reimbursable_or_tax_tracking: Mapped[str] = mapped_column(String(50), default="tax_tracking")
    mileage_rate: Mapped[Optional[float]] = mapped_column(Float)
    estimated_deduction_value: Mapped[Optional[float]] = mapped_column(Float)
    confirmed_deduction_value: Mapped[Optional[float]] = mapped_column(Float)
    confirmation_status: Mapped[str] = mapped_column(Enum(MileageStatus), default=MileageStatus.PROPOSED.value)
    google_sheet_synced: Mapped[bool] = mapped_column(Boolean, default=False)
    synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    route: Mapped[Optional["DeliveryRoute"]] = relationship("DeliveryRoute", back_populates="mileage_entries")


# ─────────────────────────────────────────────────────────────
# Cook Plan & Assembly Plan
# ─────────────────────────────────────────────────────────────

class CookPlanTask(TimestampMixin, Base):
    __tablename__ = "cook_plan_tasks"

    cook_task_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_start_date: Mapped[Optional[date]] = mapped_column(Date)
    delivery_day: Mapped[Optional[str]] = mapped_column(String(20))
    priority: Mapped[int] = mapped_column(Integer, default=5)
    task_day: Mapped[Optional[date]] = mapped_column(Date)
    task_type: Mapped[Optional[str]] = mapped_column(String(100))
    recipe_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recipes.recipe_id"))
    ingredient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ingredients.ingredient_id"))
    raw_quantity_needed: Mapped[Optional[float]] = mapped_column(Float)
    cooked_quantity_needed: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    dependency: Mapped[Optional[str]] = mapped_column(Text)
    assigned_to: Mapped[Optional[str]] = mapped_column(String(100))
    estimated_time_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    actual_time_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Enum(TaskStatus), default=TaskStatus.PENDING.value)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class AssemblyPlanTask(TimestampMixin, Base):
    __tablename__ = "assembly_plan_tasks"

    assembly_task_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_start_date: Mapped[Optional[date]] = mapped_column(Date)
    delivery_day: Mapped[Optional[str]] = mapped_column(String(20))
    priority: Mapped[int] = mapped_column(Integer, default=5)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.order_id"))
    recipe_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recipes.recipe_id"))
    cooked_batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooked_batches.cooked_batch_id"))
    cooked_quantity_to_assemble: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    containers_needed: Mapped[Optional[int]] = mapped_column(Integer)
    labels_needed: Mapped[Optional[int]] = mapped_column(Integer)
    assigned_to: Mapped[Optional[str]] = mapped_column(String(100))
    packing_notes: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Enum(TaskStatus), default=TaskStatus.PENDING.value)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Website Menu & Capacity
# ─────────────────────────────────────────────────────────────

class WebsiteMenu(TimestampMixin, Base):
    __tablename__ = "website_menu"

    menu_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    menu_week: Mapped[Optional[str]] = mapped_column(String(20))
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    active_on_site: Mapped[bool] = mapped_column(Boolean, default=True)
    max_order_quantity: Mapped[Optional[int]] = mapped_column(Integer)
    cutoff_date: Mapped[Optional[date]] = mapped_column(Date)
    cutoff_time: Mapped[Optional[str]] = mapped_column(String(10))
    sold_out_status: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    recipe: Mapped["Recipe"] = relationship("Recipe", back_populates="menu_records")


class MenuCapacity(TimestampMixin, Base):
    __tablename__ = "menu_capacity"

    capacity_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    menu_week: Mapped[Optional[str]] = mapped_column(String(20))
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    max_quantity_available: Mapped[Optional[int]] = mapped_column(Integer)
    quantity_sold: Mapped[int] = mapped_column(Integer, default=0)
    quantity_remaining: Mapped[Optional[int]] = mapped_column(Integer)
    sold_out_status: Mapped[bool] = mapped_column(Boolean, default=False)
    cutoff_date: Mapped[Optional[date]] = mapped_column(Date)
    cutoff_time: Mapped[Optional[str]] = mapped_column(String(10))
    capacity_status: Mapped[str] = mapped_column(Enum(CapacityStatus), default=CapacityStatus.OPEN.value)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    recipe: Mapped["Recipe"] = relationship("Recipe", back_populates="capacity_records")


# ─────────────────────────────────────────────────────────────
# Refunds / Credits / Comps
# ─────────────────────────────────────────────────────────────

class OrderAdjustment(TimestampMixin, Base):
    __tablename__ = "order_adjustments"

    adjustment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.order_id"))
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    adjustment_type: Mapped[str] = mapped_column(Enum(AdjustmentType))
    amount: Mapped[Optional[float]] = mapped_column(Float)
    reason_category: Mapped[Optional[str]] = mapped_column(String(100))
    reason_notes: Mapped[Optional[str]] = mapped_column(Text)
    approved_by: Mapped[Optional[str]] = mapped_column(String(100))
    approval_status: Mapped[str] = mapped_column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING.value)
    payment_adjustment_status: Mapped[Optional[str]] = mapped_column(String(50))
    inventory_impact: Mapped[Optional[str]] = mapped_column(Text)
    sales_tax_adjustment_needed: Mapped[bool] = mapped_column(Boolean, default=False)
    revenue_adjustment_needed: Mapped[bool] = mapped_column(Boolean, default=False)
    replacement_order_id: Mapped[Optional[int]] = mapped_column(Integer)
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Meal Profitability
# ─────────────────────────────────────────────────────────────

class MealProfitability(TimestampMixin, Base):
    __tablename__ = "meal_profitability"

    profitability_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    menu_week: Mapped[Optional[str]] = mapped_column(String(20))
    calorie_size: Mapped[Optional[str]] = mapped_column(String(50))
    selling_price: Mapped[Optional[float]] = mapped_column(Float)
    estimated_ingredient_cost: Mapped[Optional[float]] = mapped_column(Float)
    estimated_sauce_spice_cost: Mapped[Optional[float]] = mapped_column(Float)
    estimated_packaging_cost: Mapped[Optional[float]] = mapped_column(Float)
    estimated_labor_minutes: Mapped[Optional[float]] = mapped_column(Float)
    estimated_labor_cost: Mapped[Optional[float]] = mapped_column(Float)
    estimated_delivery_allocation: Mapped[Optional[float]] = mapped_column(Float)
    estimated_total_cost: Mapped[Optional[float]] = mapped_column(Float)
    estimated_gross_profit: Mapped[Optional[float]] = mapped_column(Float)
    estimated_margin_percentage: Mapped[Optional[float]] = mapped_column(Float)
    actual_cost_available: Mapped[bool] = mapped_column(Boolean, default=False)
    actual_total_cost: Mapped[Optional[float]] = mapped_column(Float)
    actual_gross_profit: Mapped[Optional[float]] = mapped_column(Float)
    actual_margin_percentage: Mapped[Optional[float]] = mapped_column(Float)
    calculation_date: Mapped[Optional[date]] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    recipe: Mapped["Recipe"] = relationship("Recipe", back_populates="profitability_records")


# ─────────────────────────────────────────────────────────────
# Forecasting
# ─────────────────────────────────────────────────────────────

class Forecast(TimestampMixin, Base):
    __tablename__ = "forecasts"

    forecast_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    forecast_period_start: Mapped[Optional[date]] = mapped_column(Date)
    forecast_period_end: Mapped[Optional[date]] = mapped_column(Date)
    forecast_type: Mapped[str] = mapped_column(Enum(ForecastType))
    recipe_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recipes.recipe_id"))
    ingredient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ingredients.ingredient_id"))
    packaging_id: Mapped[Optional[int]] = mapped_column(ForeignKey("packaging_inventory.packaging_id"))
    historical_average: Mapped[Optional[float]] = mapped_column(Float)
    forecast_quantity: Mapped[Optional[float]] = mapped_column(Float)
    confidence_level: Mapped[Optional[str]] = mapped_column(String(50))
    suggested_par_level: Mapped[Optional[float]] = mapped_column(Float)
    suggested_reorder_quantity: Mapped[Optional[float]] = mapped_column(Float)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Order Change History
# ─────────────────────────────────────────────────────────────

class OrderChangeHistory(TimestampMixin, Base):
    __tablename__ = "order_change_history"

    change_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.order_id"), nullable=False)
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    changed_field: Mapped[Optional[str]] = mapped_column(String(200))
    old_value: Mapped[Optional[str]] = mapped_column(Text)
    new_value: Mapped[Optional[str]] = mapped_column(Text)
    change_type: Mapped[Optional[str]] = mapped_column(String(100))
    change_reason: Mapped[Optional[str]] = mapped_column(Text)
    changed_by: Mapped[Optional[str]] = mapped_column(String(100))
    change_source: Mapped[Optional[str]] = mapped_column(String(100))
    requires_recalculation: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_label_reprint: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_route_review: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_customer_confirmation: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_linear_issue: Mapped[bool] = mapped_column(Boolean, default=False)
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    order: Mapped["Order"] = relationship("Order", back_populates="changes")


# ─────────────────────────────────────────────────────────────
# Labels & Label Batches
# ─────────────────────────────────────────────────────────────

class LabelBatch(TimestampMixin, Base):
    __tablename__ = "label_batches"

    label_batch_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_name: Mapped[Optional[str]] = mapped_column(String(200))
    delivery_date: Mapped[Optional[date]] = mapped_column(Date)
    delivery_day: Mapped[Optional[str]] = mapped_column(String(20))
    route_id: Mapped[Optional[int]] = mapped_column(ForeignKey("delivery_routes.route_id"))
    recipe_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recipes.recipe_id"))
    label_type: Mapped[Optional[str]] = mapped_column(String(50))
    export_type: Mapped[Optional[str]] = mapped_column(String(50))
    file_path: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Enum(LabelStatus), default=LabelStatus.DRAFT.value)
    printed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    labels: Mapped[list["Label"]] = relationship("Label", back_populates="label_batch")


class Label(TimestampMixin, Base):
    __tablename__ = "labels"

    label_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    label_batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("label_batches.label_batch_id"))
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.order_id"))
    order_item_id: Mapped[Optional[int]] = mapped_column(ForeignKey("order_items.order_item_id"))
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    recipe_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recipes.recipe_id"))
    cooked_batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooked_batches.cooked_batch_id"))
    label_type: Mapped[Optional[str]] = mapped_column(String(50))
    label_text: Mapped[Optional[str]] = mapped_column(Text)
    label_size: Mapped[Optional[str]] = mapped_column(String(50))
    label_template: Mapped[Optional[str]] = mapped_column(String(100))
    label_status: Mapped[str] = mapped_column(Enum(LabelStatus), default=LabelStatus.DRAFT.value)
    printed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    printed_by: Mapped[Optional[str]] = mapped_column(String(100))
    reprint_reason: Mapped[Optional[str]] = mapped_column(Text)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    file_path: Mapped[Optional[str]] = mapped_column(Text)
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    label_batch: Mapped[Optional["LabelBatch"]] = relationship("LabelBatch", back_populates="labels")
    order_item: Mapped[Optional["OrderItem"]] = relationship("OrderItem", back_populates="labels")


# ─────────────────────────────────────────────────────────────
# Packing Records
# ─────────────────────────────────────────────────────────────

class PackingRecord(TimestampMixin, Base):
    __tablename__ = "packing_records"

    packing_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.order_id"), nullable=False, unique=True)
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.customer_id"))
    delivery_or_pickup: Mapped[str] = mapped_column(String(20), default="DELIVERY")
    meal_count: Mapped[int] = mapped_column(Integer, default=0)
    bags_needed: Mapped[int] = mapped_column(Integer, default=1)
    containers_needed: Mapped[int] = mapped_column(Integer, default=0)
    sauce_cups_needed: Mapped[int] = mapped_column(Integer, default=0)
    labels_needed: Mapped[int] = mapped_column(Integer, default=0)
    packing_status: Mapped[str] = mapped_column(String(50), default="PENDING")
    packed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    packed_by: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    order: Mapped["Order"] = relationship("Order", back_populates="packing_record")


# ─────────────────────────────────────────────────────────────
# Linear Integration
# ─────────────────────────────────────────────────────────────

class LinearLink(TimestampMixin, Base):
    __tablename__ = "linear_links"

    linear_link_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_type: Mapped[Optional[str]] = mapped_column(String(100))
    source_id: Mapped[Optional[str]] = mapped_column(String(100))
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    linear_issue_url: Mapped[Optional[str]] = mapped_column(Text)
    linear_team_id: Mapped[Optional[str]] = mapped_column(String(100))
    linear_project_id: Mapped[Optional[str]] = mapped_column(String(100))
    linear_status: Mapped[Optional[str]] = mapped_column(String(100))
    synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class LinearIssueRule(Base):
    __tablename__ = "linear_issue_rules"

    rule_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    trigger_type: Mapped[Optional[str]] = mapped_column(String(100))
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    linear_team_id: Mapped[Optional[str]] = mapped_column(String(100))
    linear_project_id: Mapped[Optional[str]] = mapped_column(String(100))
    default_assignee: Mapped[Optional[str]] = mapped_column(String(100))
    default_label: Mapped[Optional[str]] = mapped_column(String(100))
    priority: Mapped[int] = mapped_column(Integer, default=3)
    title_template: Mapped[Optional[str]] = mapped_column(Text)
    description_template: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class LinearSyncLog(TimestampMixin, Base):
    __tablename__ = "linear_sync_log"

    sync_log_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action_type: Mapped[Optional[str]] = mapped_column(String(100))
    source_type: Mapped[Optional[str]] = mapped_column(String(100))
    source_id: Mapped[Optional[str]] = mapped_column(String(100))
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(Enum(SyncStatus), default=SyncStatus.PENDING.value)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Backup & Sync Queue
# ─────────────────────────────────────────────────────────────

class Backup(TimestampMixin, Base):
    __tablename__ = "backups"

    backup_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    backup_type: Mapped[Optional[str]] = mapped_column(String(50))
    backup_status: Mapped[str] = mapped_column(Enum(BackupStatus), default=BackupStatus.IN_PROGRESS.value)
    backup_file_path: Mapped[Optional[str]] = mapped_column(Text)
    included_database: Mapped[bool] = mapped_column(Boolean, default=True)
    included_exports: Mapped[bool] = mapped_column(Boolean, default=False)
    included_photos: Mapped[bool] = mapped_column(Boolean, default=False)
    included_config_templates: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[Optional[str]] = mapped_column(String(100))
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
    notes: Mapped[Optional[str]] = mapped_column(Text)


class SyncQueueItem(TimestampMixin, Base):
    __tablename__ = "sync_queue"

    sync_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sync_type: Mapped[Optional[str]] = mapped_column(String(100))
    source_record_type: Mapped[Optional[str]] = mapped_column(String(100))
    source_record_id: Mapped[Optional[str]] = mapped_column(String(100))
    sync_status: Mapped[str] = mapped_column(Enum(SyncStatus), default=SyncStatus.PENDING.value)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# ─────────────────────────────────────────────────────────────
# Processing Errors
# ─────────────────────────────────────────────────────────────

class ProcessingError(Base):
    __tablename__ = "processing_errors"

    error_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[Optional[str]] = mapped_column(String(100))
    record_id: Mapped[Optional[str]] = mapped_column(String(100))
    error_type: Mapped[Optional[str]] = mapped_column(String(100))
    message: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="OPEN")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    linear_issue_id: Mapped[Optional[str]] = mapped_column(String(100))
