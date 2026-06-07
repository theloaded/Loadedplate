"""Pydantic v2 schemas for all major Loaded Plate Ops models.

Each entity has:
  - A ``Create`` schema (no id/timestamps, for inserts)
  - A ``Read`` schema  (includes id and timestamps, orm_mode enabled)
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict

from loaded_plate_ops.app.db.models import (
    AdjustmentType,
    ApprovalStatus,
    BackupStatus,
    CapacityStatus,
    CommunicationStatus,
    CommunicationType,
    GroceryRunStatus,
    LabelStatus,
    MileageSource,
    MileageStatus,
    OrderStatus,
    PaymentStatus,
    RouteStatus,
    RouteType,
    StopStatus,
    SyncStatus,
    TaskStatus,
)


# ─────────────────────────────────────────────────────────────
# Customer
# ─────────────────────────────────────────────────────────────

class CustomerCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    default_delivery_address: Optional[str] = None
    delivery_notes: Optional[str] = None
    pickup_preference: Optional[str] = None
    dietary_notes: Optional[str] = None
    allergies: Optional[str] = None
    customer_status: str = "ACTIVE"


class CustomerRead(CustomerCreate):
    model_config = ConfigDict(from_attributes=True)

    customer_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Order
# ─────────────────────────────────────────────────────────────

class OrderCreate(BaseModel):
    website_order_id: Optional[str] = None
    google_sheet_row_id: Optional[str] = None
    gmail_message_id: Optional[str] = None
    customer_id: Optional[int] = None
    order_date: Optional[date] = None
    requested_delivery_date: Optional[date] = None
    delivery_or_pickup: str = "DELIVERY"
    delivery_address: Optional[str] = None
    county: Optional[str] = None
    delivery_day: Optional[str] = None
    order_status: OrderStatus = OrderStatus.NEW
    payment_status: PaymentStatus = PaymentStatus.UNPAID
    payment_type: Optional[str] = None
    payment_link: Optional[str] = None
    sales_tax_amount: Optional[float] = None
    order_subtotal: Optional[float] = None
    order_total: Optional[float] = None
    customer_notes: Optional[str] = None
    internal_notes: Optional[str] = None
    needs_review_reason: Optional[str] = None
    order_locked: bool = False
    locked_reason: Optional[str] = None
    locked_at: Optional[datetime] = None


class OrderRead(OrderCreate):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Order Item
# ─────────────────────────────────────────────────────────────

class OrderItemCreate(BaseModel):
    order_id: int
    recipe_id: Optional[int] = None
    meal_name: str
    quantity: int = 1
    calorie_size: Optional[str] = None
    macro_request: Optional[str] = None
    sauce_options: Optional[str] = None
    spice_level: Optional[str] = None
    substitutions: Optional[str] = None
    allergen_flags: Optional[str] = None
    label_notes: Optional[str] = None
    packing_notes: Optional[str] = None


class OrderItemRead(OrderItemCreate):
    model_config = ConfigDict(from_attributes=True)

    order_item_id: int


# ─────────────────────────────────────────────────────────────
# Payment
# ─────────────────────────────────────────────────────────────

class PaymentCreate(BaseModel):
    order_id: int
    payment_status: PaymentStatus = PaymentStatus.UNPAID
    payment_type: Optional[str] = None
    payment_link: Optional[str] = None
    amount_due: Optional[float] = None
    amount_paid: Optional[float] = None
    confirmation_source: Optional[str] = None
    confirmation_date: Optional[date] = None
    notes: Optional[str] = None


class PaymentRead(PaymentCreate):
    model_config = ConfigDict(from_attributes=True)

    payment_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Customer Communication
# ─────────────────────────────────────────────────────────────

class CustomerCommunicationCreate(BaseModel):
    customer_id: Optional[int] = None
    order_id: Optional[int] = None
    communication_type: CommunicationType
    channel: str = "email"
    recipient: Optional[str] = None
    subject: Optional[str] = None
    message_body: Optional[str] = None
    status: CommunicationStatus = CommunicationStatus.DRAFT
    sent_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    failure_reason: Optional[str] = None
    gmail_message_id: Optional[str] = None
    linear_issue_id: Optional[str] = None
    notes: Optional[str] = None


class CustomerCommunicationRead(CustomerCommunicationCreate):
    model_config = ConfigDict(from_attributes=True)

    communication_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Recipe
# ─────────────────────────────────────────────────────────────

class RecipeCreate(BaseModel):
    meal_name: str
    active_status: bool = True
    menu_week: Optional[str] = None
    yield_servings: int = 1
    default_calorie_size: Optional[str] = None
    supported_calorie_sizes: Optional[str] = None
    allergens: Optional[str] = None
    prep_notes: Optional[str] = None
    cook_notes: Optional[str] = None
    assembly_notes: Optional[str] = None
    storage_notes: Optional[str] = None
    reheating_notes: Optional[str] = None
    label_notes: Optional[str] = None


class RecipeRead(RecipeCreate):
    model_config = ConfigDict(from_attributes=True)

    recipe_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Ingredient
# ─────────────────────────────────────────────────────────────

class IngredientCreate(BaseModel):
    ingredient_name: str
    category: Optional[str] = None
    inventory_unit: Optional[str] = None
    purchase_unit: Optional[str] = None
    conversion_factor: Optional[float] = None
    preferred_store: Optional[str] = None
    estimated_unit_cost: Optional[float] = None
    sales_tax_category: Optional[str] = None
    storage_type: Optional[str] = None
    shelf_life_days: Optional[int] = None
    allergen_flag: Optional[str] = None
    notes: Optional[str] = None


class IngredientRead(IngredientCreate):
    model_config = ConfigDict(from_attributes=True)

    ingredient_id: int


# ─────────────────────────────────────────────────────────────
# Recipe Ingredient
# ─────────────────────────────────────────────────────────────

class RecipeIngredientCreate(BaseModel):
    recipe_id: int
    ingredient_id: int
    raw_amount_per_serving: Optional[float] = None
    raw_unit: Optional[str] = None
    cooked_amount_per_serving: Optional[float] = None
    cooked_unit: Optional[str] = None
    unit_conversion_notes: Optional[str] = None
    required_or_optional: str = "required"
    sauce_or_spice_component: bool = False
    scaling_rule: Optional[str] = None
    prep_state: Optional[str] = None


class RecipeIngredientRead(RecipeIngredientCreate):
    model_config = ConfigDict(from_attributes=True)

    recipe_ingredient_id: int


# ─────────────────────────────────────────────────────────────
# Inventory Item
# ─────────────────────────────────────────────────────────────

class InventoryItemCreate(BaseModel):
    ingredient_id: int
    current_quantity: float = 0.0
    unit: Optional[str] = None
    par_level: Optional[float] = None
    reorder_threshold: Optional[float] = None
    storage_location: Optional[str] = None
    expiration_date: Optional[date] = None
    best_by_date: Optional[date] = None
    last_counted_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None
    notes: Optional[str] = None


class InventoryItemRead(InventoryItemCreate):
    model_config = ConfigDict(from_attributes=True)

    inventory_item_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Inventory Lot
# ─────────────────────────────────────────────────────────────

class InventoryLotCreate(BaseModel):
    ingredient_id: int
    lot_number: Optional[str] = None
    pending_lot_number: Optional[str] = None
    source_type: Optional[str] = None
    purchase_date: Optional[date] = None
    opened_date: Optional[date] = None
    used_date: Optional[date] = None
    best_by_date: Optional[date] = None
    quantity_received: Optional[float] = None
    quantity_remaining: Optional[float] = None
    unit: Optional[str] = None
    vendor: Optional[str] = None
    receipt_id: Optional[int] = None
    photo_path: Optional[str] = None
    package_photo_path: Optional[str] = None
    can_or_package_label_photo_path: Optional[str] = None
    ingredient_number: Optional[str] = None
    notes: Optional[str] = None


class InventoryLotRead(InventoryLotCreate):
    model_config = ConfigDict(from_attributes=True)

    lot_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Grocery Run
# ─────────────────────────────────────────────────────────────

class GroceryRunCreate(BaseModel):
    week_start_date: Optional[date] = None
    status: GroceryRunStatus = GroceryRunStatus.DRAFT
    estimated_total: Optional[float] = None
    approved_at: Optional[datetime] = None
    notes: Optional[str] = None


class GroceryRunRead(GroceryRunCreate):
    model_config = ConfigDict(from_attributes=True)

    grocery_run_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Grocery Item
# ─────────────────────────────────────────────────────────────

class GroceryItemCreate(BaseModel):
    grocery_run_id: int
    ingredient_id: Optional[int] = None
    category: Optional[str] = None
    needed_quantity: Optional[float] = None
    on_hand_quantity: Optional[float] = None
    shortage_quantity: Optional[float] = None
    suggested_buy_quantity: Optional[float] = None
    purchase_unit: Optional[str] = None
    estimated_unit_cost: Optional[float] = None
    estimated_total_cost: Optional[float] = None
    preferred_store: Optional[str] = None
    urgency: Optional[str] = None
    status: str = "NEEDED"
    notes: Optional[str] = None


class GroceryItemRead(GroceryItemCreate):
    model_config = ConfigDict(from_attributes=True)

    grocery_item_id: int


# ─────────────────────────────────────────────────────────────
# Receipt
# ─────────────────────────────────────────────────────────────

class ReceiptCreate(BaseModel):
    vendor: Optional[str] = None
    purchase_date: Optional[date] = None
    payment_method: Optional[str] = None
    receipt_total: Optional[float] = None
    sales_tax_paid: Optional[float] = None
    receipt_photo_path: Optional[str] = None
    entered_by: Optional[str] = None
    status: str = "DRAFT"
    notes: Optional[str] = None


class ReceiptRead(ReceiptCreate):
    model_config = ConfigDict(from_attributes=True)

    receipt_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Receipt Item
# ─────────────────────────────────────────────────────────────

class ReceiptItemCreate(BaseModel):
    receipt_id: int
    ingredient_id: Optional[int] = None
    packaging_id: Optional[int] = None
    item_description: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    item_cost: Optional[float] = None
    sales_tax: Optional[float] = None
    tax_category: Optional[str] = None
    inventory_lot_id: Optional[int] = None
    notes: Optional[str] = None


class ReceiptItemRead(ReceiptItemCreate):
    model_config = ConfigDict(from_attributes=True)

    receipt_item_id: int


# ─────────────────────────────────────────────────────────────
# Cost Entry
# ─────────────────────────────────────────────────────────────

class CostEntryCreate(BaseModel):
    date: Optional[date] = None
    vendor: Optional[str] = None
    category: Optional[str] = None
    item_description: Optional[str] = None
    amount: Optional[float] = None
    sales_tax: Optional[float] = None
    payment_method: Optional[str] = None
    receipt_id: Optional[int] = None
    tax_category: Optional[str] = None
    estimated_or_confirmed: str = "ESTIMATED"
    notes: Optional[str] = None


class CostEntryRead(CostEntryCreate):
    model_config = ConfigDict(from_attributes=True)

    cost_entry_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Delivery Route
# ─────────────────────────────────────────────────────────────

class DeliveryRouteCreate(BaseModel):
    route_date: Optional[date] = None
    route_type: RouteType = RouteType.DELIVERY
    delivery_day: Optional[str] = None
    county_or_zone: Optional[str] = None
    driver_name: Optional[str] = None
    vehicle_name: Optional[str] = None
    start_location: Optional[str] = None
    end_location: Optional[str] = None
    route_status: RouteStatus = RouteStatus.PROPOSED
    estimated_miles: Optional[float] = None
    actual_miles: Optional[float] = None
    estimated_drive_time_minutes: Optional[int] = None
    actual_drive_time_minutes: Optional[int] = None
    route_provider: Optional[str] = None
    optimized_by_provider: bool = False
    manual_adjustments_made: bool = False
    map_link: Optional[str] = None
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    approved_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None


class DeliveryRouteRead(DeliveryRouteCreate):
    model_config = ConfigDict(from_attributes=True)

    route_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Route Stop
# ─────────────────────────────────────────────────────────────

class RouteStopCreate(BaseModel):
    route_id: int
    stop_number: int
    order_id: Optional[int] = None
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    delivery_or_pickup: str = "DELIVERY"
    delivery_window: Optional[str] = None
    order_size: Optional[str] = None
    bags_needed: Optional[int] = None
    delivery_notes: Optional[str] = None
    gate_code_or_access_notes: Optional[str] = None
    parking_notes: Optional[str] = None
    contact_preference: Optional[str] = None
    estimated_arrival_time: Optional[str] = None
    actual_arrival_time: Optional[str] = None
    stop_status: StopStatus = StopStatus.PENDING
    proof_or_notes: Optional[str] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None


class RouteStopRead(RouteStopCreate):
    model_config = ConfigDict(from_attributes=True)

    route_stop_id: int


# ─────────────────────────────────────────────────────────────
# Mileage Entry
# ─────────────────────────────────────────────────────────────

class MileageEntryCreate(BaseModel):
    route_id: Optional[int] = None
    trip_date: Optional[date] = None
    trip_type: Optional[str] = None
    business_purpose: Optional[str] = None
    driver_name: Optional[str] = None
    vehicle_name: Optional[str] = None
    starting_location: Optional[str] = None
    ending_location: Optional[str] = None
    odometer_start: Optional[float] = None
    odometer_end: Optional[float] = None
    estimated_miles: Optional[float] = None
    actual_miles: Optional[float] = None
    mileage_source: MileageSource = MileageSource.MANUAL_ENTRY
    round_trip: bool = False
    reimbursable_or_tax_tracking: str = "tax_tracking"
    mileage_rate: Optional[float] = None
    estimated_deduction_value: Optional[float] = None
    confirmed_deduction_value: Optional[float] = None
    confirmation_status: MileageStatus = MileageStatus.PROPOSED
    google_sheet_synced: bool = False
    synced_at: Optional[datetime] = None
    notes: Optional[str] = None


class MileageEntryRead(MileageEntryCreate):
    model_config = ConfigDict(from_attributes=True)

    mileage_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Label
# ─────────────────────────────────────────────────────────────

class LabelCreate(BaseModel):
    label_batch_id: Optional[int] = None
    order_id: Optional[int] = None
    order_item_id: Optional[int] = None
    customer_id: Optional[int] = None
    recipe_id: Optional[int] = None
    cooked_batch_id: Optional[int] = None
    label_type: Optional[str] = None
    label_text: Optional[str] = None
    label_size: Optional[str] = None
    label_template: Optional[str] = None
    label_status: LabelStatus = LabelStatus.DRAFT
    printed_at: Optional[datetime] = None
    printed_by: Optional[str] = None
    reprint_reason: Optional[str] = None
    version_number: int = 1
    file_path: Optional[str] = None
    linear_issue_id: Optional[str] = None
    notes: Optional[str] = None


class LabelRead(LabelCreate):
    model_config = ConfigDict(from_attributes=True)

    label_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Label Batch
# ─────────────────────────────────────────────────────────────

class LabelBatchCreate(BaseModel):
    batch_name: Optional[str] = None
    delivery_date: Optional[date] = None
    delivery_day: Optional[str] = None
    route_id: Optional[int] = None
    recipe_id: Optional[int] = None
    label_type: Optional[str] = None
    export_type: Optional[str] = None
    file_path: Optional[str] = None
    status: LabelStatus = LabelStatus.DRAFT
    printed_at: Optional[datetime] = None
    notes: Optional[str] = None


class LabelBatchRead(LabelBatchCreate):
    model_config = ConfigDict(from_attributes=True)

    label_batch_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Packing Record
# ─────────────────────────────────────────────────────────────

class PackingRecordCreate(BaseModel):
    order_id: int
    customer_id: Optional[int] = None
    delivery_or_pickup: str = "DELIVERY"
    meal_count: int = 0
    bags_needed: int = 1
    containers_needed: int = 0
    sauce_cups_needed: int = 0
    labels_needed: int = 0
    packing_status: str = "PENDING"
    packed_at: Optional[datetime] = None
    packed_by: Optional[str] = None
    notes: Optional[str] = None


class PackingRecordRead(PackingRecordCreate):
    model_config = ConfigDict(from_attributes=True)

    packing_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Order Adjustment
# ─────────────────────────────────────────────────────────────

class OrderAdjustmentCreate(BaseModel):
    order_id: Optional[int] = None
    customer_id: Optional[int] = None
    adjustment_type: AdjustmentType
    amount: Optional[float] = None
    reason_category: Optional[str] = None
    reason_notes: Optional[str] = None
    approved_by: Optional[str] = None
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    payment_adjustment_status: Optional[str] = None
    inventory_impact: Optional[str] = None
    sales_tax_adjustment_needed: bool = False
    revenue_adjustment_needed: bool = False
    replacement_order_id: Optional[int] = None
    linear_issue_id: Optional[str] = None
    notes: Optional[str] = None


class OrderAdjustmentRead(OrderAdjustmentCreate):
    model_config = ConfigDict(from_attributes=True)

    adjustment_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Meal Profitability
# ─────────────────────────────────────────────────────────────

class MealProfitabilityCreate(BaseModel):
    recipe_id: int
    menu_week: Optional[str] = None
    calorie_size: Optional[str] = None
    selling_price: Optional[float] = None
    estimated_ingredient_cost: Optional[float] = None
    estimated_sauce_spice_cost: Optional[float] = None
    estimated_packaging_cost: Optional[float] = None
    estimated_labor_minutes: Optional[float] = None
    estimated_labor_cost: Optional[float] = None
    estimated_delivery_allocation: Optional[float] = None
    estimated_total_cost: Optional[float] = None
    estimated_gross_profit: Optional[float] = None
    estimated_margin_percentage: Optional[float] = None
    actual_cost_available: bool = False
    actual_total_cost: Optional[float] = None
    actual_gross_profit: Optional[float] = None
    actual_margin_percentage: Optional[float] = None
    calculation_date: Optional[date] = None
    notes: Optional[str] = None


class MealProfitabilityRead(MealProfitabilityCreate):
    model_config = ConfigDict(from_attributes=True)

    profitability_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Order Change History
# ─────────────────────────────────────────────────────────────

class OrderChangeHistoryCreate(BaseModel):
    order_id: int
    customer_id: Optional[int] = None
    changed_field: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    change_type: Optional[str] = None
    change_reason: Optional[str] = None
    changed_by: Optional[str] = None
    change_source: Optional[str] = None
    requires_recalculation: bool = False
    requires_label_reprint: bool = False
    requires_route_review: bool = False
    requires_customer_confirmation: bool = False
    requires_linear_issue: bool = False
    linear_issue_id: Optional[str] = None
    notes: Optional[str] = None


class OrderChangeHistoryRead(OrderChangeHistoryCreate):
    model_config = ConfigDict(from_attributes=True)

    change_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Cook Plan Task
# ─────────────────────────────────────────────────────────────

class CookPlanTaskCreate(BaseModel):
    week_start_date: Optional[date] = None
    delivery_day: Optional[str] = None
    priority: int = 5
    task_day: Optional[date] = None
    task_type: Optional[str] = None
    recipe_id: Optional[int] = None
    ingredient_id: Optional[int] = None
    raw_quantity_needed: Optional[float] = None
    cooked_quantity_needed: Optional[float] = None
    unit: Optional[str] = None
    dependency: Optional[str] = None
    assigned_to: Optional[str] = None
    estimated_time_minutes: Optional[int] = None
    actual_time_minutes: Optional[int] = None
    status: TaskStatus = TaskStatus.PENDING
    notes: Optional[str] = None


class CookPlanTaskRead(CookPlanTaskCreate):
    model_config = ConfigDict(from_attributes=True)

    cook_task_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Assembly Plan Task
# ─────────────────────────────────────────────────────────────

class AssemblyPlanTaskCreate(BaseModel):
    week_start_date: Optional[date] = None
    delivery_day: Optional[str] = None
    priority: int = 5
    order_id: Optional[int] = None
    recipe_id: Optional[int] = None
    cooked_batch_id: Optional[int] = None
    cooked_quantity_to_assemble: Optional[float] = None
    unit: Optional[str] = None
    containers_needed: Optional[int] = None
    labels_needed: Optional[int] = None
    assigned_to: Optional[str] = None
    packing_notes: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    notes: Optional[str] = None


class AssemblyPlanTaskRead(AssemblyPlanTaskCreate):
    model_config = ConfigDict(from_attributes=True)

    assembly_task_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Website Menu
# ─────────────────────────────────────────────────────────────

class WebsiteMenuCreate(BaseModel):
    menu_week: Optional[str] = None
    recipe_id: int
    active_on_site: bool = True
    max_order_quantity: Optional[int] = None
    cutoff_date: Optional[date] = None
    cutoff_time: Optional[str] = None
    sold_out_status: bool = False
    notes: Optional[str] = None


class WebsiteMenuRead(WebsiteMenuCreate):
    model_config = ConfigDict(from_attributes=True)

    menu_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Menu Capacity
# ─────────────────────────────────────────────────────────────

class MenuCapacityCreate(BaseModel):
    menu_week: Optional[str] = None
    recipe_id: int
    max_quantity_available: Optional[int] = None
    quantity_sold: int = 0
    quantity_remaining: Optional[int] = None
    sold_out_status: bool = False
    cutoff_date: Optional[date] = None
    cutoff_time: Optional[str] = None
    capacity_status: CapacityStatus = CapacityStatus.OPEN
    reason: Optional[str] = None
    notes: Optional[str] = None


class MenuCapacityRead(MenuCapacityCreate):
    model_config = ConfigDict(from_attributes=True)

    capacity_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Cooked Batch
# ─────────────────────────────────────────────────────────────

class CookedBatchCreate(BaseModel):
    recipe_id: int
    batch_date: Optional[date] = None
    source_lot_ids: Optional[str] = None
    generated_lot_number: Optional[str] = None
    raw_quantity_used: Optional[float] = None
    cooked_quantity_produced: Optional[float] = None
    unit: Optional[str] = None
    cook_notes: Optional[str] = None
    storage_location: Optional[str] = None
    best_by_date: Optional[date] = None
    status: str = "ACTIVE"


class CookedBatchRead(CookedBatchCreate):
    model_config = ConfigDict(from_attributes=True)

    cooked_batch_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Packaging Inventory
# ─────────────────────────────────────────────────────────────

class PackagingInventoryCreate(BaseModel):
    item_name: str
    category: Optional[str] = None
    current_quantity: float = 0.0
    par_level: Optional[float] = None
    unit_cost: Optional[float] = None
    supplier: Optional[str] = None
    reorder_link: Optional[str] = None
    notes: Optional[str] = None


class PackagingInventoryRead(PackagingInventoryCreate):
    model_config = ConfigDict(from_attributes=True)

    packaging_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Backup
# ─────────────────────────────────────────────────────────────

class BackupCreate(BaseModel):
    backup_type: Optional[str] = None
    backup_status: BackupStatus = BackupStatus.IN_PROGRESS
    backup_file_path: Optional[str] = None
    included_database: bool = True
    included_exports: bool = False
    included_photos: bool = False
    included_config_templates: bool = False
    created_by: Optional[str] = None
    file_size: Optional[int] = None
    error_message: Optional[str] = None
    linear_issue_id: Optional[str] = None
    notes: Optional[str] = None


class BackupRead(BackupCreate):
    model_config = ConfigDict(from_attributes=True)

    backup_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Sync Queue Item
# ─────────────────────────────────────────────────────────────

class SyncQueueItemCreate(BaseModel):
    sync_type: Optional[str] = None
    source_record_type: Optional[str] = None
    source_record_id: Optional[str] = None
    sync_status: SyncStatus = SyncStatus.PENDING
    attempts: int = 0
    last_attempt_at: Optional[datetime] = None
    next_retry_at: Optional[datetime] = None
    error_message: Optional[str] = None
    notes: Optional[str] = None


class SyncQueueItemRead(SyncQueueItemCreate):
    model_config = ConfigDict(from_attributes=True)

    sync_id: int
    created_at: datetime
    updated_at: datetime


# ─────────────────────────────────────────────────────────────
# Processing Error
# ─────────────────────────────────────────────────────────────

class ProcessingErrorCreate(BaseModel):
    source: Optional[str] = None
    record_id: Optional[str] = None
    error_type: Optional[str] = None
    message: Optional[str] = None
    status: str = "OPEN"
    resolved_at: Optional[datetime] = None
    linear_issue_id: Optional[str] = None


class ProcessingErrorRead(ProcessingErrorCreate):
    model_config = ConfigDict(from_attributes=True)

    error_id: int
    created_at: datetime
