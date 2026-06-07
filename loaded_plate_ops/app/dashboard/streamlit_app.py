"""The Loaded Plate Ops — Streamlit Dashboard.

Run with:
    streamlit run loaded_plate_ops/app/dashboard/streamlit_app.py
"""

from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import streamlit as st

# ── Path setup ────────────────────────────────────────────────────────────────
# Allow running from repo root without installing the package.
_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# ── App config (must be first Streamlit call) ─────────────────────────────────
st.set_page_config(
    page_title="The Loaded Plate Ops",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Imports ───────────────────────────────────────────────────────────────────
from loaded_plate_ops.app.config import get_settings
from loaded_plate_ops.app.db.database import init_db, get_db
from loaded_plate_ops.app.db.seed import seed_demo_data
from loaded_plate_ops.app.db.models import (
    Order, OrderStatus, PaymentStatus,
    CustomerCommunication, CommunicationStatus,
    GroceryRun, GroceryRunStatus,
    Label, LabelStatus,
    DeliveryRoute, RouteStatus,
    MileageEntry, MileageStatus,
    CookPlanTask, AssemblyPlanTask, TaskStatus,
    MenuCapacity, CapacityStatus,
    OrderAdjustment, ApprovalStatus,
    MealProfitability, Forecast,
    ProcessingError, Backup, BackupStatus,
    Recipe, Ingredient, InventoryItem,
    LinearIssueRule, LinearLink,
    Receipt, CostEntry, TaxCashflow,
    Customer,
)

# ── Services ──────────────────────────────────────────────────────────────────
from loaded_plate_ops.app.services import (
    order_service,
    communication_service,
    grocery_service,
    label_service,
    mileage_service,
    route_service,
    cook_plan_service,
    assembly_plan_service,
    backup_service,
    inventory_service,
    recipe_service,
    refund_credit_service,
    payment_service,
    profitability_service,
    forecasting_service,
    capacity_service,
    linear_service,
)
from loaded_plate_ops.app.utils.dates import week_start


# ═════════════════════════════════════════════════════════════════════════════
# Database Initialisation (cached for the process lifetime)
# ═════════════════════════════════════════════════════════════════════════════

@st.cache_resource
def _setup_db() -> None:
    """Idempotent: create tables and seed demo data once per process."""
    init_db()
    with get_db() as session:
        seed_demo_data(session)


_setup_db()


# ═════════════════════════════════════════════════════════════════════════════
# Helpers
# ═════════════════════════════════════════════════════════════════════════════

def _settings():
    return get_settings()


def _safe_mode_banner():
    cfg = _settings()
    if cfg.safe_mode:
        st.warning(
            "**SAFE MODE ON** — External writes (email, payments, inventory adjustments) "
            "are blocked. Set `SAFE_MODE=false` in `.env` to enable.",
            icon="🔒",
        )
    if cfg.dry_run:
        st.info(
            "**DRY-RUN MODE ON** — API calls (Google Sheets, Linear) will be simulated, "
            "not executed. Set `DRY_RUN=false` in `.env` to enable live calls.",
            icon="🧪",
        )


def _order_status_badge(status: str) -> str:
    colours = {
        "NEW": "🟡",
        "NEEDS_REVIEW": "🔴",
        "APPROVED": "🟢",
        "PAYMENT_PENDING": "🟠",
        "PAID": "🟢",
        "SCHEDULED": "🔵",
        "COOKING": "🟠",
        "COOKED": "🟢",
        "PACKING": "🔵",
        "PACKED": "🟢",
        "OUT_FOR_DELIVERY": "🔵",
        "COMPLETED": "✅",
        "CANCELLED": "⬛",
        "ISSUE": "🔴",
    }
    return f"{colours.get(status, '⚪')} {status}"


def _payment_badge(status: str) -> str:
    colours = {
        "UNPAID": "🔴",
        "PENDING": "🟡",
        "PAID": "🟢",
        "PARTIAL": "🟠",
        "REFUNDED": "🔵",
        "COMPED": "🔵",
        "OVERDUE": "🔴",
    }
    return f"{colours.get(status, '⚪')} {status}"


def _comm_badge(status: str) -> str:
    colours = {
        "DRAFT": "⚪",
        "NEEDS_REVIEW": "🔴",
        "APPROVED": "🟢",
        "SENT": "✅",
        "FAILED": "🔴",
        "CANCELLED": "⬛",
    }
    return f"{colours.get(status, '⚪')} {status}"


def _task_badge(status: str) -> str:
    colours = {
        "PENDING": "🟡",
        "IN_PROGRESS": "🔵",
        "COMPLETED": "✅",
        "SKIPPED": "⬛",
        "BLOCKED": "🔴",
    }
    return f"{colours.get(status, '⚪')} {status}"


def _days_ago(dt) -> int:
    if dt is None:
        return 0
    if isinstance(dt, datetime):
        return (datetime.utcnow() - dt).days
    return (date.today() - dt).days


def _empty_state(msg: str = "No records found."):
    st.info(msg, icon="ℹ️")


# ═════════════════════════════════════════════════════════════════════════════
# Sidebar Navigation
# ═════════════════════════════════════════════════════════════════════════════

cfg = _settings()

with st.sidebar:
    st.markdown(f"## {cfg.business_name}")
    st.caption(f"Env: **{cfg.app_env}**")
    if cfg.safe_mode:
        st.error("🔒 SAFE MODE ON")
    else:
        st.success("🔓 Safe Mode OFF")
    if cfg.dry_run:
        st.warning("🧪 Dry-Run ON")
    else:
        st.success("⚡ Dry-Run OFF")
    st.divider()

    PAGE_OPTIONS = [
        "Home / Today",
        "New Website Orders",
        "Orders Needing Review",
        "Customer Communications",
        "Payment Review",
        "Weekly Ingredient Needs",
        "Inventory",
        "Grocery List",
        "Receipts & Costs",
        "Tax & Cash Flow",
        "Labels",
        "Packing",
        "Cook Plan",
        "Assembly Plan",
        "Delivery Routes",
        "Mileage",
        "Menu Capacity",
        "Refunds & Credits",
        "Meal Profitability",
        "Forecasting",
        "Recipes",
        "Order History",
        "Linear Issues",
        "Backup & Recovery",
        "Settings",
        "Processing Errors",
    ]

    page = st.radio("Navigate", PAGE_OPTIONS, label_visibility="collapsed")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Home / Today
# ═════════════════════════════════════════════════════════════════════════════

if page == "Home / Today":
    st.title("Home / Today")
    _safe_mode_banner()

    today = date.today()

    with get_db() as session:
        try:
            all_orders = order_service.get_orders(session)
            today_orders = [
                o for o in all_orders
                if o.requested_delivery_date == today
            ]
            unpaid = [
                o for o in all_orders
                if o.payment_status in (PaymentStatus.UNPAID.value, PaymentStatus.PENDING.value)
            ]
            needs_review = [
                o for o in all_orders
                if o.order_status == OrderStatus.NEEDS_REVIEW.value
            ]
            from sqlalchemy import select
            open_errors = list(
                session.scalars(
                    select(ProcessingError).where(ProcessingError.status == "OPEN")
                ).all()
            )
            pending_comms = communication_service.get_pending_communications(session)

            # Metrics row
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Orders Today", len(today_orders))
            c2.metric("Unpaid Orders", len(unpaid))
            c3.metric("Pending Comms", len(pending_comms))
            c4.metric("Open Errors", len(open_errors))

            st.divider()

            # Orders due this week
            ws = week_start(today)
            we = ws + timedelta(days=6)
            week_orders = [
                o for o in all_orders
                if o.requested_delivery_date and ws <= o.requested_delivery_date <= we
                and o.order_status not in (OrderStatus.COMPLETED.value, OrderStatus.CANCELLED.value)
            ]
            st.subheader(f"Orders Due This Week ({ws} – {we})")
            if week_orders:
                rows = []
                for o in week_orders:
                    cname = o.customer.name if o.customer else "Unknown"
                    rows.append({
                        "Order ID": o.order_id,
                        "Customer": cname,
                        "Delivery Date": str(o.requested_delivery_date),
                        "Day": o.delivery_day or "",
                        "Type": o.delivery_or_pickup,
                        "Status": _order_status_badge(o.order_status),
                        "Payment": _payment_badge(o.payment_status),
                    })
                st.dataframe(rows, use_container_width=True)
            else:
                _empty_state("No orders due this week.")

            st.divider()
            st.subheader("Quick Links")
            cols = st.columns(4)
            cols[0].page_link("streamlit_app.py", label="New Orders", icon="📥")
            cols[1].page_link("streamlit_app.py", label="Orders Needing Review", icon="🔍")
            cols[2].page_link("streamlit_app.py", label="Grocery List", icon="🛒")
            cols[3].page_link("streamlit_app.py", label="Delivery Routes", icon="🚗")

        except Exception as exc:
            st.error(f"Error loading dashboard: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: New Website Orders
# ═════════════════════════════════════════════════════════════════════════════

elif page == "New Website Orders":
    st.title("New Website Orders")
    _safe_mode_banner()

    st.markdown("Import orders from Google Sheets or load demo orders for testing.")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📥 Import from Google Sheets", use_container_width=True):
            if not cfg.google_credentials_configured:
                st.warning("Google credentials not configured. Set `GOOGLE_SERVICE_ACCOUNT_JSON` in `.env`.")
            else:
                try:
                    from loaded_plate_ops.app.sheets_client import SheetsClient
                    client = SheetsClient()
                    rows = client.get_order_rows(dry_run=cfg.dry_run)
                    st.session_state["imported_rows"] = rows
                    st.success(f"Imported {len(rows)} rows from Google Sheets.")
                except Exception as exc:
                    st.error(f"Google Sheets import failed: {exc}")

    with col2:
        if st.button("🎭 Load Demo Orders", use_container_width=True):
            demo_rows = [
                {
                    "website_order_id": f"DEMO-IMPORT-{i}",
                    "customer_name": f"Demo Customer {i}",
                    "email": f"demo{i}@example.com",
                    "phone": f"555-000-{1000+i}",
                    "delivery_or_pickup": "DELIVERY",
                    "delivery_address": f"{100+i} Demo St, Atlanta, GA 30301",
                    "county": "Fulton",
                    "delivery_day": "Saturday",
                    "requested_delivery_date": (date.today() + timedelta(days=5)).isoformat(),
                    "payment_type": "Venmo",
                    "meals_selected": [
                        {"meal_name": "Grilled Chicken & Rice", "quantity": 5, "calorie_size": "standard"}
                    ],
                    "customer_notes": f"Demo import row {i}",
                }
                for i in range(1, 4)
            ]
            st.session_state["imported_rows"] = demo_rows
            st.success(f"Loaded {len(demo_rows)} demo rows.")

    # Show imported rows
    if "imported_rows" in st.session_state:
        rows = st.session_state["imported_rows"]
        st.subheader(f"Imported Rows ({len(rows)})")
        row_display = []
        for r in rows:
            row_display.append({
                "Order ID": r.get("website_order_id", ""),
                "Customer": r.get("customer_name", ""),
                "Email": r.get("email", ""),
                "Delivery Date": r.get("requested_delivery_date", ""),
                "Type": r.get("delivery_or_pickup", ""),
                "Payment": r.get("payment_type", ""),
            })
        st.dataframe(row_display, use_container_width=True)

        if st.button("⚙️ Parse & Import All Rows", type="primary"):
            imported_count = 0
            errors = []
            with get_db() as session:
                for row in rows:
                    try:
                        order_service.import_order_from_dict(session, row)
                        imported_count += 1
                    except Exception as exc:
                        errors.append(f"Row {row.get('website_order_id', '?')}: {exc}")
            if imported_count:
                st.success(f"Successfully imported {imported_count} orders.")
            for err in errors:
                st.warning(err)
            if imported_count:
                del st.session_state["imported_rows"]
                st.rerun()


# ═════════════════════════════════════════════════════════════════════════════
# Page: Orders Needing Review
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Orders Needing Review":
    st.title("Orders Needing Review")
    _safe_mode_banner()

    with get_db() as session:
        try:
            orders = order_service.get_orders(session, status=OrderStatus.NEEDS_REVIEW)
            if not orders:
                _empty_state("No orders currently need review. All good!")
            else:
                st.metric("Orders Needing Review", len(orders))
                for o in orders:
                    cname = o.customer.name if o.customer else "Unknown"
                    age_days = _days_ago(o.created_at)
                    color = "🔴" if age_days > 2 else ("🟠" if age_days > 0 else "🟡")
                    with st.expander(
                        f"{color} Order #{o.order_id} — {cname} | "
                        f"{o.requested_delivery_date} | {age_days}d old",
                        expanded=(age_days > 1),
                    ):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Customer:** {cname}")
                            st.write(f"**Email:** {o.customer.email if o.customer else 'N/A'}")
                            st.write(f"**Delivery:** {o.requested_delivery_date} ({o.delivery_day})")
                            st.write(f"**Type:** {o.delivery_or_pickup}")
                            st.write(f"**Payment:** {_payment_badge(o.payment_status)}")
                            st.write(f"**Payment Type:** {o.payment_type or 'N/A'}")
                        with col2:
                            st.write(f"**Order Status:** {_order_status_badge(o.order_status)}")
                            st.write(f"**Age:** {age_days} day(s)")
                            if o.needs_review_reason:
                                st.warning(f"**Review Reason:** {o.needs_review_reason}")
                            if o.customer_notes:
                                st.write(f"**Customer Notes:** {o.customer_notes}")

                        if o.order_items:
                            st.write("**Items:**")
                            for item in o.order_items:
                                st.write(
                                    f"  - {item.meal_name} x{item.quantity}"
                                    f"{' (' + item.calorie_size + ')' if item.calorie_size else ''}"
                                    f"{' [ALLERGENS: ' + item.allergen_flags + ']' if item.allergen_flags else ''}"
                                )

                        if st.button(f"✅ Approve Order #{o.order_id}", key=f"approve_order_{o.order_id}"):
                            try:
                                with get_db() as sess2:
                                    order_service.approve_order(sess2, o.order_id)
                                st.success(f"Order #{o.order_id} approved!")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Could not approve: {exc}")
        except Exception as exc:
            st.error(f"Error loading orders: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Customer Communications
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Customer Communications":
    st.title("Customer Communications")
    _safe_mode_banner()

    with get_db() as session:
        try:
            from sqlalchemy import select
            all_comms = list(session.scalars(
                select(CustomerCommunication).order_by(CustomerCommunication.created_at.desc())
            ).all())

            if not all_comms:
                _empty_state("No communications on record yet.")
            else:
                # Group by status
                by_status: dict[str, list] = {}
                for comm in all_comms:
                    s = comm.status
                    by_status.setdefault(s, []).append(comm)

                status_order = [
                    CommunicationStatus.NEEDS_REVIEW.value,
                    CommunicationStatus.DRAFT.value,
                    CommunicationStatus.APPROVED.value,
                    CommunicationStatus.SENT.value,
                    CommunicationStatus.FAILED.value,
                    CommunicationStatus.CANCELLED.value,
                ]
                for status in status_order:
                    comms_in_status = by_status.get(status, [])
                    if not comms_in_status:
                        continue
                    st.subheader(f"{_comm_badge(status)} ({len(comms_in_status)})")
                    for comm in comms_in_status:
                        cname = comm.customer.name if comm.customer else "Unknown"
                        label = (
                            f"#{comm.communication_id} — {comm.communication_type} | "
                            f"{cname} | {comm.channel} | {comm.created_at.strftime('%Y-%m-%d') if comm.created_at else ''}"
                        )
                        with st.expander(label):
                            st.write(f"**Subject:** {comm.subject or 'N/A'}")
                            st.write(f"**Recipient:** {comm.recipient or 'N/A'}")
                            st.write(f"**Order ID:** {comm.order_id or 'N/A'}")
                            if comm.message_body:
                                st.text_area(
                                    "Message Body",
                                    comm.message_body,
                                    height=150,
                                    key=f"body_{comm.communication_id}",
                                    disabled=True,
                                )
                            if comm.failure_reason:
                                st.error(f"Failure: {comm.failure_reason}")

                            act_col1, act_col2 = st.columns(2)
                            if status in (CommunicationStatus.DRAFT.value, CommunicationStatus.NEEDS_REVIEW.value):
                                with act_col1:
                                    if st.button(f"✅ Approve", key=f"approve_comm_{comm.communication_id}"):
                                        try:
                                            with get_db() as sess2:
                                                communication_service.approve_communication(sess2, comm.communication_id)
                                            st.success("Communication approved!")
                                            st.rerun()
                                        except Exception as exc:
                                            st.error(f"Error: {exc}")

                            if status == CommunicationStatus.APPROVED.value:
                                with act_col1:
                                    if cfg.safe_mode:
                                        st.warning("Safe mode ON — cannot mark as sent externally.")
                                    elif st.button(f"📤 Mark Sent", key=f"mark_sent_{comm.communication_id}"):
                                        try:
                                            with get_db() as sess2:
                                                communication_service.mark_sent(sess2, comm.communication_id)
                                            st.success("Marked as sent!")
                                            st.rerun()
                                        except Exception as exc:
                                            st.error(f"Error: {exc}")
        except Exception as exc:
            st.error(f"Error loading communications: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Payment Review
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Payment Review":
    st.title("Payment Review")
    _safe_mode_banner()

    with get_db() as session:
        try:
            from sqlalchemy import select
            unpaid_orders = list(session.scalars(
                select(Order).where(
                    Order.payment_status.in_([
                        PaymentStatus.UNPAID.value,
                        PaymentStatus.PENDING.value,
                        PaymentStatus.OVERDUE.value,
                    ])
                ).order_by(Order.created_at)
            ).all())

            if not unpaid_orders:
                _empty_state("No unpaid orders found. All caught up!")
            else:
                st.metric("Unpaid / Pending Orders", len(unpaid_orders))
                for o in unpaid_orders:
                    cname = o.customer.name if o.customer else "Unknown"
                    age_days = _days_ago(o.created_at)
                    with st.expander(
                        f"Order #{o.order_id} — {cname} | "
                        f"{_payment_badge(o.payment_status)} | {age_days}d since order"
                    ):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Customer:** {cname}")
                            st.write(f"**Email:** {o.customer.email if o.customer else 'N/A'}")
                            st.write(f"**Order Date:** {o.order_date}")
                            st.write(f"**Delivery Date:** {o.requested_delivery_date}")
                            st.write(f"**Total:** ${o.order_total:.2f}" if o.order_total else "**Total:** TBD")
                            st.write(f"**Payment Type:** {o.payment_type or 'N/A'}")
                            st.write(f"**Days Old:** {age_days}")
                        with col2:
                            if o.customer:
                                msg = payment_service.generate_payment_link_message(o, o.customer)
                                with st.expander("📝 Draft Payment Message"):
                                    st.text_area(
                                        "Message",
                                        msg,
                                        height=200,
                                        key=f"pay_msg_{o.order_id}",
                                        disabled=True,
                                    )

                        st.write("---")
                        if cfg.safe_mode:
                            st.warning("Safe mode ON — cannot mark orders as paid.")
                        else:
                            with st.form(key=f"mark_paid_{o.order_id}"):
                                st.write("**Mark Order Paid**")
                                confirm_source = st.text_input(
                                    "Confirmation Source",
                                    placeholder="e.g. Venmo screenshot, Cash App ID",
                                    key=f"confirm_src_{o.order_id}",
                                )
                                amount_paid = st.number_input(
                                    "Amount Paid",
                                    min_value=0.0,
                                    value=float(o.order_total or 0),
                                    key=f"amount_{o.order_id}",
                                )
                                submitted = st.form_submit_button("💳 Mark Paid")
                                if submitted:
                                    if not confirm_source:
                                        st.error("Confirmation source is required.")
                                    else:
                                        try:
                                            with get_db() as sess2:
                                                # Create a payment record first if needed
                                                from loaded_plate_ops.app.db.models import Payment
                                                existing_payment = sess2.scalars(
                                                    select(Payment).where(Payment.order_id == o.order_id)
                                                ).first()
                                                if existing_payment is None:
                                                    p = payment_service.create_payment_record(
                                                        sess2, o.order_id, float(o.order_total or amount_paid)
                                                    )
                                                    payment_id = p.payment_id
                                                else:
                                                    payment_id = existing_payment.payment_id
                                                payment_service.mark_paid(
                                                    sess2, payment_id, amount_paid, confirm_source
                                                )
                                            st.success(f"Order #{o.order_id} marked as paid!")
                                            st.rerun()
                                        except PermissionError as exc:
                                            st.error(str(exc))
                                        except Exception as exc:
                                            st.error(f"Error: {exc}")
        except Exception as exc:
            st.error(f"Error loading payment review: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Weekly Ingredient Needs
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Weekly Ingredient Needs":
    st.title("Weekly Ingredient Needs")

    ws = week_start()
    selected_week = st.date_input("Week Starting (Monday)", value=ws)

    with get_db() as session:
        try:
            from sqlalchemy import select as sa_select
            orders_this_week = list(session.scalars(
                sa_select(Order).where(
                    Order.requested_delivery_date >= selected_week,
                    Order.requested_delivery_date <= selected_week + timedelta(days=6),
                    Order.order_status.in_([
                        OrderStatus.APPROVED.value,
                        OrderStatus.SCHEDULED.value,
                        OrderStatus.COOKING.value,
                    ]),
                )
            ).all())

            if not orders_this_week:
                _empty_state(
                    f"No approved orders found for the week of {selected_week}."
                )
            else:
                st.write(f"**{len(orders_this_week)} approved orders** for week of {selected_week}.")
                from collections import defaultdict
                combined: dict[str, dict] = defaultdict(
                    lambda: {"total_amount": 0.0, "unit": "", "needs_review": False, "reasons": []}
                )
                for o in orders_this_week:
                    try:
                        needs = recipe_service.calculate_order_ingredient_needs(session, o.order_id)
                        for n in needs:
                            name = n["ingredient_name"]
                            combined[name]["total_amount"] += n["total_amount"]
                            combined[name]["unit"] = n["unit"]
                            if n["needs_review"]:
                                combined[name]["needs_review"] = True
                                if n.get("review_reason"):
                                    combined[name]["reasons"].append(n["review_reason"])
                    except Exception as exc:
                        st.warning(f"Skipping order #{o.order_id}: {exc}")

                rows = []
                for name, info in sorted(combined.items()):
                    rows.append({
                        "Ingredient": name,
                        "Total Needed": f"{info['total_amount']:.3f}",
                        "Unit": info["unit"],
                        "Needs Review": "⚠️ Yes" if info["needs_review"] else "✅ No",
                        "Review Notes": "; ".join(info["reasons"]) if info["reasons"] else "",
                    })
                st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Error computing ingredient needs: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Inventory
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Inventory":
    st.title("Inventory")

    with get_db() as session:
        try:
            items = inventory_service.get_inventory(session)
            if not items:
                _empty_state("No inventory items found. Add ingredients and inventory records.")
            else:
                rows = []
                for item in items:
                    ing = item.ingredient
                    name = ing.ingredient_name if ing else f"Ingredient #{item.ingredient_id}"
                    on_hand = item.current_quantity or 0.0
                    par = item.par_level or 0.0
                    reorder = item.reorder_threshold or 0.0
                    status = "✅ OK"
                    if on_hand <= reorder:
                        status = "🔴 REORDER"
                    elif on_hand <= par:
                        status = "🟠 LOW"
                    rows.append({
                        "Ingredient": name,
                        "Category": ing.category if ing else "",
                        "On Hand": f"{on_hand:.2f}",
                        "Unit": item.unit or "",
                        "Par Level": f"{par:.2f}",
                        "Reorder Threshold": f"{reorder:.2f}",
                        "Location": item.storage_location or "",
                        "Status": status,
                    })
                st.dataframe(rows, use_container_width=True)
                below_par = [r for r in rows if "REORDER" in r["Status"] or "LOW" in r["Status"]]
                if below_par:
                    st.warning(f"{len(below_par)} item(s) at or below par level.")
        except Exception as exc:
            st.error(f"Error loading inventory: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Grocery List
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Grocery List":
    st.title("Grocery List")
    _safe_mode_banner()

    ws = week_start()

    with get_db() as session:
        try:
            active_runs = grocery_service.get_active_grocery_runs(session)

            col1, col2 = st.columns([1, 2])
            with col1:
                if st.button("🛒 Generate Grocery Run for Current Week", type="primary"):
                    try:
                        with get_db() as sess2:
                            run = grocery_service.generate_grocery_run(sess2, ws)
                        st.success(
                            f"Grocery Run #{run.grocery_run_id} created! "
                            f"Est. Total: ${run.estimated_total or 0:.2f}"
                        )
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error generating run: {exc}")

            if not active_runs:
                _empty_state("No active grocery runs. Generate one to get started.")
            else:
                for run in active_runs:
                    status_icon = {
                        "DRAFT": "📝",
                        "NEEDS_REVIEW": "🔴",
                        "APPROVED": "🟢",
                        "SHOPPING": "🛒",
                        "COMPLETED": "✅",
                    }.get(run.status, "⚪")
                    with st.expander(
                        f"{status_icon} Grocery Run #{run.grocery_run_id} — "
                        f"Week of {run.week_start_date} | {run.status} | "
                        f"Est. ${run.estimated_total or 0:.2f}",
                        expanded=(run.status in ("DRAFT", "NEEDS_REVIEW")),
                    ):
                        items = run.items
                        if not items:
                            st.write("No items in this run.")
                        else:
                            # Group by store
                            by_store: dict[str, list] = {}
                            for item in items:
                                store = item.preferred_store or "Unknown Store"
                                by_store.setdefault(store, []).append(item)

                            for store, store_items in sorted(by_store.items()):
                                st.write(f"**{store}**")
                                store_rows = []
                                for si in store_items:
                                    store_rows.append({
                                        "Item": si.category or "",
                                        "Needed": f"{si.needed_quantity:.2f}",
                                        "On Hand": f"{si.on_hand_quantity:.2f}" if si.on_hand_quantity else "?",
                                        "Buy": f"{si.suggested_buy_quantity:.2f}",
                                        "Unit": si.purchase_unit or "",
                                        "Est. Cost": f"${si.estimated_total_cost:.2f}" if si.estimated_total_cost else "?",
                                        "Urgency": si.urgency or "",
                                        "Status": si.status,
                                    })
                                st.dataframe(store_rows, use_container_width=True)

                        st.write(f"**Estimated Total:** ${run.estimated_total or 0:.2f}")
                        if run.status in ("DRAFT", "NEEDS_REVIEW"):
                            if st.button(f"✅ Approve Grocery Run #{run.grocery_run_id}", key=f"approve_gr_{run.grocery_run_id}"):
                                try:
                                    with get_db() as sess2:
                                        grocery_service.approve_grocery_run(sess2, run.grocery_run_id)
                                    st.success("Grocery run approved!")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Error: {exc}")
        except Exception as exc:
            st.error(f"Error loading grocery list: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Receipts & Costs
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Receipts & Costs":
    st.title("Receipts & Costs")

    with get_db() as session:
        try:
            from sqlalchemy import select as sa_select
            receipts = list(session.scalars(
                sa_select(Receipt).order_by(Receipt.purchase_date.desc())
            ).all())
            cost_entries = list(session.scalars(
                sa_select(CostEntry).order_by(CostEntry.date.desc())
            ).all())

            st.subheader(f"Receipts ({len(receipts)})")
            if receipts:
                rows = []
                for r in receipts:
                    rows.append({
                        "ID": r.receipt_id,
                        "Vendor": r.vendor or "",
                        "Date": str(r.purchase_date or ""),
                        "Total": f"${r.receipt_total:.2f}" if r.receipt_total else "",
                        "Tax Paid": f"${r.sales_tax_paid:.2f}" if r.sales_tax_paid else "",
                        "Method": r.payment_method or "",
                        "Status": r.status,
                    })
                st.dataframe(rows, use_container_width=True)
            else:
                _empty_state("No receipts recorded yet.")

            st.divider()
            st.subheader(f"Cost Entries ({len(cost_entries)})")
            if cost_entries:
                rows2 = []
                for c in cost_entries:
                    rows2.append({
                        "ID": c.cost_entry_id,
                        "Date": str(c.date or ""),
                        "Vendor": c.vendor or "",
                        "Category": c.category or "",
                        "Description": c.item_description or "",
                        "Amount": f"${c.amount:.2f}" if c.amount else "",
                        "Tax": f"${c.sales_tax:.2f}" if c.sales_tax else "",
                        "Type": c.estimated_or_confirmed,
                    })
                st.dataframe(rows2, use_container_width=True)
            else:
                _empty_state("No cost entries recorded yet.")
        except Exception as exc:
            st.error(f"Error loading receipts & costs: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Tax & Cash Flow
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Tax & Cash Flow":
    st.title("Tax & Cash Flow")

    with get_db() as session:
        try:
            from sqlalchemy import select as sa_select
            records = list(session.scalars(
                sa_select(TaxCashflow).order_by(TaxCashflow.period_start.desc())
            ).all())

            if not records:
                _empty_state("No tax/cash flow records found. Records are generated from sync data.")
            else:
                for rec in records:
                    period = f"{rec.period_start} — {rec.period_end}" if rec.period_start else "Unknown Period"
                    with st.expander(f"Period: {period} | Status: {rec.status}"):
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Sales Total", f"${rec.sales_total:.2f}" if rec.sales_total else "N/A")
                        c2.metric("Tax Collected", f"${rec.sales_tax_collected:.2f}" if rec.sales_tax_collected else "N/A")
                        c3.metric("Tax Due (Est.)", f"${rec.sales_tax_due_estimate:.2f}" if rec.sales_tax_due_estimate else "N/A")
                        c4, c5 = st.columns(2)
                        c4.metric("Federal Income Tax (Est.)", f"${rec.federal_income_tax_estimate:.2f}" if rec.federal_income_tax_estimate else "N/A")
                        c5.metric("Quarterly Tax Est.", f"${rec.quarterly_tax_estimate:.2f}" if rec.quarterly_tax_estimate else "N/A")
                        if rec.cash_flow_notes:
                            st.write(f"**Notes:** {rec.cash_flow_notes}")
                        if rec.reminder_date:
                            st.write(f"**Reminder Date:** {rec.reminder_date}")
        except Exception as exc:
            st.error(f"Error loading tax/cash flow: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Labels
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Labels":
    st.title("Labels")

    with get_db() as session:
        try:
            from sqlalchemy import select as sa_select
            all_orders = order_service.get_orders(session)
            active_orders = [
                o for o in all_orders
                if o.order_status not in (OrderStatus.CANCELLED.value, OrderStatus.COMPLETED.value)
            ]

            st.subheader("Generate Labels")
            order_options = {
                f"Order #{o.order_id} — {o.customer.name if o.customer else 'Unknown'} ({o.requested_delivery_date})": o.order_id
                for o in active_orders
            }

            if order_options:
                selected_label = st.selectbox("Select Order", list(order_options.keys()))
                selected_order_id = order_options[selected_label]

                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("🏷️ Generate Meal Labels"):
                        try:
                            with get_db() as sess2:
                                labels = label_service.generate_meal_labels(sess2, selected_order_id)
                                sess2.commit()
                            st.success(f"Generated {len(labels)} meal labels.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Error: {exc}")
                with col2:
                    if st.button("📦 Generate Packing Label"):
                        try:
                            with get_db() as sess2:
                                label_service.generate_packing_label(sess2, selected_order_id)
                                sess2.commit()
                            st.success("Packing label generated.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Error: {exc}")
            else:
                st.info("No active orders to generate labels for.")

            st.divider()
            st.subheader("All Labels")
            all_labels = list(session.scalars(
                sa_select(Label).order_by(Label.label_id.desc())
            ).all())

            if not all_labels:
                _empty_state("No labels generated yet.")
            else:
                rows = []
                for lbl in all_labels:
                    rows.append({
                        "Label ID": lbl.label_id,
                        "Type": lbl.label_type or "",
                        "Order ID": lbl.order_id or "",
                        "Status": lbl.label_status,
                        "Size": lbl.label_size or "",
                        "Version": lbl.version_number,
                        "Printed At": str(lbl.printed_at or ""),
                    })
                st.dataframe(rows, use_container_width=True)

                with col3 if order_options else st.columns(1)[0]:
                    if st.button("📤 Export Labels to CSV"):
                        try:
                            import tempfile
                            label_ids = [lbl.label_id for lbl in all_labels]
                            with tempfile.NamedTemporaryFile(
                                suffix=".csv", delete=False, mode="w"
                            ) as f:
                                path = f.name
                            with get_db() as sess2:
                                label_service.export_labels_to_csv(sess2, label_ids, path)
                            with open(path) as f:
                                csv_content = f.read()
                            st.download_button(
                                "⬇️ Download CSV",
                                csv_content,
                                file_name="labels_export.csv",
                                mime="text/csv",
                            )
                        except Exception as exc:
                            st.error(f"Export failed: {exc}")

                # Per-order label preview
                if active_orders:
                    st.subheader("Label Preview by Order")
                    for o in active_orders:
                        order_labels = [l for l in all_labels if l.order_id == o.order_id]
                        if order_labels:
                            cname = o.customer.name if o.customer else "Unknown"
                            with st.expander(f"Order #{o.order_id} — {cname} ({len(order_labels)} labels)"):
                                for lbl in order_labels:
                                    st.code(lbl.label_text or "", language=None)
        except Exception as exc:
            st.error(f"Error loading labels: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Packing
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Packing":
    st.title("Packing")

    with get_db() as session:
        try:
            from sqlalchemy import select as sa_select
            from loaded_plate_ops.app.db.models import PackingRecord
            records = list(session.scalars(
                sa_select(PackingRecord).order_by(PackingRecord.packing_id.desc())
            ).all())
            orders = order_service.get_orders(session, status=OrderStatus.APPROVED)

            st.subheader(f"Packing Records ({len(records)})")
            if records:
                rows = []
                for pr in records:
                    cname = ""
                    if pr.order:
                        cname = pr.order.customer.name if pr.order.customer else ""
                    rows.append({
                        "Packing ID": pr.packing_id,
                        "Order ID": pr.order_id,
                        "Customer": cname,
                        "Meals": pr.meal_count,
                        "Bags": pr.bags_needed,
                        "Containers": pr.containers_needed,
                        "Labels": pr.labels_needed,
                        "Status": pr.packing_status,
                        "Packed At": str(pr.packed_at or ""),
                    })
                st.dataframe(rows, use_container_width=True)
            else:
                _empty_state("No packing records yet. Packing records are created from the Assembly Plan.")

            st.divider()
            st.subheader(f"Approved Orders Awaiting Packing ({len(orders)})")
            if orders:
                for o in orders:
                    cname = o.customer.name if o.customer else "Unknown"
                    meal_count = sum(item.quantity for item in o.order_items)
                    st.write(
                        f"**Order #{o.order_id}** — {cname} | "
                        f"{o.requested_delivery_date} ({o.delivery_day}) | "
                        f"{meal_count} meals | {o.delivery_or_pickup}"
                    )
            else:
                _empty_state("No approved orders awaiting packing.")
        except Exception as exc:
            st.error(f"Error loading packing data: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Cook Plan
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Cook Plan":
    st.title("Cook Plan")

    ws = week_start()
    selected_week = st.date_input("Week Starting (Monday)", value=ws, key="cook_plan_week")

    with get_db() as session:
        try:
            tasks = cook_plan_service.get_cook_plan(session, selected_week)

            col1, col2 = st.columns(2)
            with col1:
                if st.button("⚙️ Generate Cook Plan for Selected Week", type="primary"):
                    try:
                        with get_db() as sess2:
                            new_tasks = cook_plan_service.generate_cook_plan(sess2, selected_week)
                            sess2.commit()
                        st.success(f"Generated {len(new_tasks)} cook plan tasks.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error: {exc}")

            if not tasks:
                _empty_state("No cook plan tasks for this week. Generate one above.")
            else:
                # Metrics
                total = len(tasks)
                done = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED.value)
                pending = sum(1 for t in tasks if t.status == TaskStatus.PENDING.value)
                c1, c2, c3 = st.columns(3)
                c1.metric("Total Tasks", total)
                c2.metric("Completed", done)
                c3.metric("Pending", pending)

                # Group by task_type
                by_type: dict[str, list] = {}
                for t in tasks:
                    by_type.setdefault(t.task_type or "Other", []).append(t)

                for task_type, type_tasks in by_type.items():
                    st.subheader(f"{task_type} ({len(type_tasks)} tasks)")
                    for t in type_tasks:
                        recipe = session.get(Recipe, t.recipe_id) if t.recipe_id else None
                        recipe_name = recipe.meal_name if recipe else f"Recipe #{t.recipe_id}"
                        done_check = t.status == TaskStatus.COMPLETED.value
                        col_a, col_b = st.columns([3, 1])
                        with col_a:
                            st.write(
                                f"{'~~' if done_check else ''}"
                                f"**{recipe_name}** | Day: {t.task_day} | "
                                f"Qty: {t.cooked_quantity_needed} | "
                                f"Est. {t.estimated_time_minutes} min"
                                f"{'~~' if done_check else ''}"
                            )
                            if t.notes:
                                st.caption(t.notes)
                        with col_b:
                            if not done_check:
                                if st.button("✅ Done", key=f"cook_done_{t.cook_task_id}"):
                                    try:
                                        with get_db() as sess2:
                                            cook_plan_service.update_task_status(
                                                sess2, t.cook_task_id, "COMPLETED"
                                            )
                                            sess2.commit()
                                        st.rerun()
                                    except Exception as exc:
                                        st.error(f"Error: {exc}")
                            else:
                                st.write("✅ Done")
        except Exception as exc:
            st.error(f"Error loading cook plan: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Assembly Plan
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Assembly Plan":
    st.title("Assembly Plan")

    ws = week_start()
    selected_week = st.date_input("Week Starting (Monday)", value=ws, key="assembly_week")

    with get_db() as session:
        try:
            tasks = assembly_plan_service.get_assembly_plan(session, selected_week)

            if st.button("⚙️ Generate Assembly Plan for Selected Week", type="primary"):
                try:
                    with get_db() as sess2:
                        new_tasks = assembly_plan_service.generate_assembly_plan(sess2, selected_week)
                        sess2.commit()
                    st.success(f"Generated {len(new_tasks)} assembly tasks.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error: {exc}")

            if not tasks:
                _empty_state("No assembly tasks for this week. Generate one above.")
            else:
                total = len(tasks)
                done = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED.value)
                total_containers = sum(t.containers_needed or 0 for t in tasks)
                total_labels = sum(t.labels_needed or 0 for t in tasks)

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Total Tasks", total)
                c2.metric("Completed", done)
                c3.metric("Containers Needed", total_containers)
                c4.metric("Labels Needed", total_labels)

                # Group by delivery day
                by_day: dict[str, list] = {}
                for t in tasks:
                    by_day.setdefault(t.delivery_day or "Unscheduled", []).append(t)

                for day, day_tasks in sorted(by_day.items()):
                    st.subheader(f"{day} ({len(day_tasks)} tasks)")
                    for t in day_tasks:
                        recipe = session.get(Recipe, t.recipe_id) if t.recipe_id else None
                        recipe_name = recipe.meal_name if recipe else "Unknown Meal"
                        is_done = t.status == TaskStatus.COMPLETED.value
                        col_a, col_b = st.columns([4, 1])
                        with col_a:
                            st.write(
                                f"**Order #{t.order_id}** | {recipe_name} | "
                                f"Qty: {int(t.cooked_quantity_to_assemble or 0)} | "
                                f"Containers: {t.containers_needed} | Labels: {t.labels_needed} | "
                                f"{_task_badge(t.status)}"
                            )
                            if t.packing_notes:
                                st.caption(f"Notes: {t.packing_notes}")
                        with col_b:
                            if not is_done:
                                if st.button("✅ Done", key=f"asm_done_{t.assembly_task_id}"):
                                    try:
                                        with get_db() as sess2:
                                            assembly_plan_service.update_task_status(
                                                sess2, t.assembly_task_id, "COMPLETED"
                                            )
                                            sess2.commit()
                                        st.rerun()
                                    except Exception as exc:
                                        st.error(f"Error: {exc}")
                            else:
                                st.write("✅")
        except Exception as exc:
            st.error(f"Error loading assembly plan: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Delivery Routes
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Delivery Routes":
    st.title("Delivery Routes")

    with get_db() as session:
        try:
            routes = route_service.get_routes(session)

            with st.expander("➕ Create New Route", expanded=False):
                with st.form("create_route_form"):
                    route_date = st.date_input("Route Date", value=date.today())
                    driver_name = st.text_input("Driver Name", value=cfg.owner_name or "Owner")
                    all_orders = order_service.get_orders(session, status=OrderStatus.APPROVED)
                    delivery_orders = [o for o in all_orders if o.delivery_or_pickup == "DELIVERY"]
                    order_options = {
                        f"#{o.order_id} — {o.customer.name if o.customer else 'Unknown'} ({o.requested_delivery_date})": o.order_id
                        for o in delivery_orders
                    }
                    selected_orders = st.multiselect(
                        "Select Orders for Route",
                        list(order_options.keys()),
                    )
                    submitted = st.form_submit_button("🚗 Create Route")
                    if submitted:
                        if not selected_orders:
                            st.error("Select at least one order.")
                        else:
                            order_ids = [order_options[o] for o in selected_orders]
                            try:
                                with get_db() as sess2:
                                    route = route_service.create_route(
                                        sess2, route_date, driver_name, order_ids
                                    )
                                    sess2.commit()
                                st.success(f"Route #{route.route_id} created with {len(order_ids)} stops!")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Error: {exc}")

            if not routes:
                _empty_state("No delivery routes yet. Create one above.")
            else:
                st.subheader(f"All Routes ({len(routes)})")
                for route in routes:
                    status_icon = {
                        "PROPOSED": "📋",
                        "APPROVED": "✅",
                        "IN_PROGRESS": "🚗",
                        "COMPLETED": "✅",
                        "CANCELLED": "⬛",
                    }.get(route.route_status, "⚪")
                    with st.expander(
                        f"{status_icon} Route #{route.route_id} — "
                        f"{route.route_date} | {route.delivery_day or ''} | "
                        f"{route.county_or_zone or ''} | {route.route_status}",
                    ):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Date:** {route.route_date}")
                            st.write(f"**Driver:** {route.driver_name or 'N/A'}")
                            st.write(f"**Type:** {route.route_type}")
                            st.write(f"**Status:** {route.route_status}")
                            st.write(f"**Est. Miles:** {route.estimated_miles or 'N/A'}")
                            st.write(f"**Est. Drive Time:** {route.estimated_drive_time_minutes or 'N/A'} min")
                        with col2:
                            if route.map_link:
                                st.markdown(f"[🗺️ Open Map Link]({route.map_link})")
                            st.write(f"**Stops:** {len(route.stops)}")
                            for stop in route.stops:
                                st.write(
                                    f"  {stop.stop_number}. {stop.customer_name or 'Unknown'} — "
                                    f"{stop.address or 'No address'} | {stop.stop_status}"
                                )

                        if route.route_status == RouteStatus.PROPOSED.value:
                            if st.button(f"✅ Approve Route #{route.route_id}", key=f"approve_route_{route.route_id}"):
                                try:
                                    with get_db() as sess2:
                                        route_service.approve_route(sess2, route.route_id)
                                        sess2.commit()
                                    st.success("Route approved!")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Error: {exc}")
        except Exception as exc:
            st.error(f"Error loading delivery routes: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Mileage
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Mileage":
    st.title("Mileage")

    with get_db() as session:
        try:
            entries = mileage_service.get_mileage_entries(session)

            if not entries:
                _empty_state("No mileage entries yet. They are created automatically with delivery routes.")
            else:
                total_est = sum(e.estimated_miles or 0 for e in entries)
                total_actual = sum(e.actual_miles or 0 for e in entries)
                total_est_deduction = sum(e.estimated_deduction_value or 0 for e in entries)
                total_confirmed_deduction = sum(e.confirmed_deduction_value or 0 for e in entries)

                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Total Entries", len(entries))
                c2.metric("Est. Miles", f"{total_est:.1f}")
                c3.metric("Est. Deduction", f"${total_est_deduction:.2f}")
                c4.metric("Confirmed Deduction", f"${total_confirmed_deduction:.2f}")

                st.subheader("Mileage Entries")
                rows = []
                for e in entries:
                    rows.append({
                        "ID": e.mileage_id,
                        "Date": str(e.trip_date or ""),
                        "Purpose": e.business_purpose or "",
                        "Est. Miles": f"{e.estimated_miles:.1f}" if e.estimated_miles else "",
                        "Actual Miles": f"{e.actual_miles:.1f}" if e.actual_miles else "",
                        "Rate": f"${e.mileage_rate:.3f}" if e.mileage_rate else "",
                        "Est. Deduction": f"${e.estimated_deduction_value:.2f}" if e.estimated_deduction_value else "",
                        "Confirmed Deduction": f"${e.confirmed_deduction_value:.2f}" if e.confirmed_deduction_value else "",
                        "Status": e.confirmation_status,
                    })
                st.dataframe(rows, use_container_width=True)

                # Confirm mileage form
                st.divider()
                st.subheader("Confirm Mileage")
                unconfirmed = [e for e in entries if e.confirmation_status != MileageStatus.CONFIRMED.value]
                if unconfirmed:
                    entry_options = {
                        f"#{e.mileage_id} — {e.trip_date} | {e.business_purpose or 'No purpose'}": e.mileage_id
                        for e in unconfirmed
                    }
                    with st.form("confirm_mileage_form"):
                        selected_entry_label = st.selectbox("Select Mileage Entry", list(entry_options.keys()))
                        selected_entry_id = entry_options[selected_entry_label]
                        actual_miles_input = st.number_input("Actual Miles", min_value=0.0, step=0.1)
                        submitted = st.form_submit_button("✅ Confirm Mileage")
                        if submitted:
                            try:
                                with get_db() as sess2:
                                    mileage_service.confirm_mileage(
                                        sess2, selected_entry_id, actual_miles_input
                                    )
                                    sess2.commit()
                                st.success("Mileage confirmed!")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Error: {exc}")
                else:
                    st.success("All mileage entries are confirmed!")

                # Export
                if st.button("📤 Export Confirmed Mileage to CSV"):
                    try:
                        import tempfile
                        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
                            path = f.name
                        with get_db() as sess2:
                            mileage_service.export_mileage_to_csv(sess2, path, status="CONFIRMED")
                        with open(path) as f:
                            csv_content = f.read()
                        st.download_button(
                            "⬇️ Download Mileage CSV",
                            csv_content,
                            file_name="mileage_confirmed.csv",
                            mime="text/csv",
                        )
                    except Exception as exc:
                        st.error(f"Export failed: {exc}")
        except Exception as exc:
            st.error(f"Error loading mileage: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Menu Capacity
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Menu Capacity":
    st.title("Menu Capacity")

    ws = week_start()
    selected_week = st.text_input("Menu Week (YYYY-MM-DD)", value=str(ws))

    with get_db() as session:
        try:
            summary = capacity_service.get_capacity_summary(session, selected_week)

            if not summary:
                _empty_state(f"No capacity records for week {selected_week}.")
            else:
                rows = []
                for cap in summary:
                    status = cap.get("capacity_status", "")
                    status_str = str(status.value) if hasattr(status, "value") else str(status)
                    icon = {
                        "OPEN": "🟢",
                        "NEAR_LIMIT": "🟠",
                        "SOLD_OUT": "🔴",
                        "CLOSED": "⬛",
                        "PAUSED": "🟡",
                    }.get(status_str, "⚪")
                    sold = cap.get("quantity_sold", 0)
                    max_qty = cap.get("max_quantity_available")
                    pct = f"{sold/max_qty*100:.0f}%" if max_qty else "N/A"
                    rows.append({
                        "Recipe": cap.get("recipe_name", ""),
                        "Week": cap.get("menu_week", ""),
                        "Max": max_qty or "Unlimited",
                        "Sold": sold,
                        "Remaining": cap.get("quantity_remaining", "N/A"),
                        "% Full": pct,
                        "Status": f"{icon} {status_str}",
                    })
                st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Error loading capacity: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Refunds & Credits
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Refunds & Credits":
    st.title("Refunds & Credits")

    with get_db() as session:
        try:
            adjustments = refund_credit_service.get_adjustments(session)

            if not adjustments:
                _empty_state("No refunds or credits on record.")
            else:
                rows = []
                for adj in adjustments:
                    rows.append({
                        "ID": adj.adjustment_id,
                        "Order ID": adj.order_id or "",
                        "Customer ID": adj.customer_id or "",
                        "Type": adj.adjustment_type,
                        "Amount": f"${adj.amount:.2f}" if adj.amount else "",
                        "Reason": adj.reason_category or "",
                        "Approval": adj.approval_status,
                        "Notes": (adj.reason_notes or "")[:60],
                    })
                st.dataframe(rows, use_container_width=True)

                st.divider()
                st.subheader("Pending Approvals")
                pending = [a for a in adjustments if a.approval_status == ApprovalStatus.PENDING.value]
                if not pending:
                    st.success("No pending adjustments.")
                else:
                    for adj in pending:
                        with st.expander(
                            f"Adjustment #{adj.adjustment_id} — {adj.adjustment_type} "
                            f"${adj.amount:.2f}" if adj.amount else f"Adjustment #{adj.adjustment_id}"
                        ):
                            st.write(f"**Order ID:** {adj.order_id}")
                            st.write(f"**Type:** {adj.adjustment_type}")
                            st.write(f"**Amount:** ${adj.amount:.2f}" if adj.amount else "**Amount:** N/A")
                            st.write(f"**Reason Category:** {adj.reason_category or 'N/A'}")
                            if adj.reason_notes:
                                st.write(f"**Notes:** {adj.reason_notes}")
                            if st.button(f"✅ Approve Adjustment #{adj.adjustment_id}", key=f"approve_adj_{adj.adjustment_id}"):
                                try:
                                    with get_db() as sess2:
                                        refund_credit_service.approve_adjustment(sess2, adj.adjustment_id)
                                        sess2.commit()
                                    st.success("Adjustment approved!")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Error: {exc}")
        except Exception as exc:
            st.error(f"Error loading adjustments: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Meal Profitability
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Meal Profitability":
    st.title("Meal Profitability")

    ws = week_start()
    selected_week = st.text_input("Menu Week (YYYY-MM-DD)", value=str(ws), key="profitability_week")

    with get_db() as session:
        try:
            summary = profitability_service.get_profitability_summary(session, selected_week)

            # Calculate for all recipes
            recipes = recipe_service.get_recipes(session)
            if recipes and st.button("📊 Calculate Profitability for All Active Recipes"):
                try:
                    with get_db() as sess2:
                        for recipe in recipes:
                            profitability_service.calculate_meal_profitability(
                                sess2,
                                recipe_id=recipe.recipe_id,
                                menu_week=selected_week,
                                calorie_size="standard",
                                selling_price=12.0,
                            )
                        sess2.commit()
                    st.success("Profitability calculated for all active recipes.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error: {exc}")

            if not summary:
                _empty_state(
                    f"No profitability data for week {selected_week}. "
                    "Click 'Calculate Profitability' to generate."
                )
            else:
                rows = []
                for s in summary:
                    margin = s.get("estimated_margin_percentage") or 0
                    margin_pct = f"{margin*100:.1f}%"
                    below = s.get("below_target_margin", False)
                    rows.append({
                        "Recipe": s.get("recipe_name", ""),
                        "Week": s.get("menu_week", ""),
                        "Size": s.get("calorie_size", ""),
                        "Selling Price": f"${s.get('selling_price', 0):.2f}",
                        "Total Cost": f"${s.get('estimated_total_cost', 0):.2f}",
                        "Gross Profit": f"${s.get('estimated_gross_profit', 0):.2f}",
                        "Margin": margin_pct,
                        "Below Target": "⚠️ Yes" if below else "✅ No",
                    })
                st.dataframe(rows, use_container_width=True)

                target = cfg.target_margin * 100
                below_target = [s for s in summary if s.get("below_target_margin")]
                if below_target:
                    st.warning(
                        f"{len(below_target)} recipe(s) below target margin of {target:.0f}%."
                    )
        except Exception as exc:
            st.error(f"Error loading profitability: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Forecasting
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Forecasting":
    st.title("Forecasting")

    with get_db() as session:
        try:
            forecasts = forecasting_service.get_forecasts(session)
            recipes = recipe_service.get_recipes(session)
            ingredients = list(session.scalars(
                __import__("sqlalchemy", fromlist=["select"]).select(Ingredient)
            ).all())

            col1, col2 = st.columns(2)
            with col1:
                if recipes and st.button("📈 Run Meal Demand Forecast (All Recipes)"):
                    try:
                        with get_db() as sess2:
                            for r in recipes:
                                forecasting_service.forecast_meal_demand(sess2, r.recipe_id)
                            sess2.commit()
                        st.success("Meal demand forecasts updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error: {exc}")
            with col2:
                if ingredients and st.button("📦 Run Ingredient Usage Forecast (All Ingredients)"):
                    try:
                        with get_db() as sess2:
                            for ing in ingredients:
                                forecasting_service.forecast_ingredient_usage(sess2, ing.ingredient_id)
                            sess2.commit()
                        st.success("Ingredient usage forecasts updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error: {exc}")

            if not forecasts:
                _empty_state("No forecasts yet. Run a forecast above.")
            else:
                rows = []
                for f in forecasts:
                    ft = f.forecast_type
                    ft_str = ft.value if hasattr(ft, "value") else str(ft)
                    rows.append({
                        "ID": f.forecast_id,
                        "Type": ft_str,
                        "Recipe ID": f.recipe_id or "",
                        "Ingredient ID": f.ingredient_id or "",
                        "Period": f"{f.forecast_period_start} to {f.forecast_period_end}",
                        "Hist. Avg": f"{f.historical_average:.2f}" if f.historical_average else "",
                        "Forecast Qty": f"{f.forecast_quantity:.2f}" if f.forecast_quantity else "",
                        "Confidence": f.confidence_level or "",
                        "Suggested Par": f"{f.suggested_par_level:.2f}" if f.suggested_par_level else "",
                    })
                st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Error loading forecasts: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Recipes
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Recipes":
    st.title("Recipes")

    show_inactive = st.checkbox("Show Inactive Recipes", value=False)

    with get_db() as session:
        try:
            recipes = recipe_service.get_recipes(session, active_only=not show_inactive)
            if not recipes:
                _empty_state("No recipes found.")
            else:
                st.metric("Recipes", len(recipes))
                for recipe in recipes:
                    with st.expander(
                        f"{'✅' if recipe.active_status else '⬛'} {recipe.meal_name} "
                        f"| Week: {recipe.menu_week or 'N/A'} "
                        f"| Allergens: {recipe.allergens or 'None'}"
                    ):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Meal Name:** {recipe.meal_name}")
                            st.write(f"**Active:** {recipe.active_status}")
                            st.write(f"**Menu Week:** {recipe.menu_week or 'N/A'}")
                            st.write(f"**Default Size:** {recipe.default_calorie_size or 'N/A'}")
                            st.write(f"**Sizes:** {recipe.supported_calorie_sizes or 'N/A'}")
                            st.write(f"**Allergens:** {recipe.allergens or 'None'}")
                        with col2:
                            if recipe.prep_notes:
                                st.write(f"**Prep Notes:** {recipe.prep_notes}")
                            if recipe.cook_notes:
                                st.write(f"**Cook Notes:** {recipe.cook_notes}")
                            if recipe.assembly_notes:
                                st.write(f"**Assembly Notes:** {recipe.assembly_notes}")
                            if recipe.storage_notes:
                                st.write(f"**Storage Notes:** {recipe.storage_notes}")
                            if recipe.reheating_notes:
                                st.write(f"**Reheating Notes:** {recipe.reheating_notes}")
                            if recipe.label_notes:
                                st.write(f"**Label Notes:** {recipe.label_notes}")

                        if recipe.recipe_ingredients:
                            st.write("**Ingredients:**")
                            for ri in recipe.recipe_ingredients:
                                ing_name = ri.ingredient.ingredient_name if ri.ingredient else f"ID {ri.ingredient_id}"
                                st.write(
                                    f"  - {ing_name}: {ri.raw_amount_per_serving} {ri.raw_unit}"
                                    f"{' (sauce/spice)' if ri.sauce_or_spice_component else ''}"
                                )
        except Exception as exc:
            st.error(f"Error loading recipes: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Order History
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Order History":
    st.title("Order History")

    status_filter_options = ["All"] + [s.value for s in OrderStatus]
    status_filter = st.selectbox("Filter by Status", status_filter_options)

    with get_db() as session:
        try:
            if status_filter == "All":
                orders = order_service.get_orders(session, limit=200)
            else:
                orders = order_service.get_orders(
                    session, status=OrderStatus(status_filter), limit=200
                )

            st.metric("Orders Found", len(orders))

            if not orders:
                _empty_state("No orders found.")
            else:
                rows = []
                for o in orders:
                    cname = o.customer.name if o.customer else "Unknown"
                    meal_count = sum(item.quantity for item in o.order_items)
                    rows.append({
                        "Order ID": o.order_id,
                        "Customer": cname,
                        "Order Date": str(o.order_date or ""),
                        "Delivery Date": str(o.requested_delivery_date or ""),
                        "Day": o.delivery_day or "",
                        "Type": o.delivery_or_pickup,
                        "Meals": meal_count,
                        "Total": f"${o.order_total:.2f}" if o.order_total else "TBD",
                        "Status": _order_status_badge(o.order_status),
                        "Payment": _payment_badge(o.payment_status),
                    })
                st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Error loading order history: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Linear Issues
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Linear Issues":
    st.title("Linear Issues")

    if not cfg.linear_configured:
        st.warning(
            "Linear is not configured. Set `LINEAR_API_KEY` and `LINEAR_TEAM_ID` "
            "in `.env` to enable live issue creation."
        )

    with get_db() as session:
        try:
            rules = linear_service.get_issue_rules(session)
            links = linear_service.get_linear_links(session)

            st.subheader(f"Issue Rules ({len(rules)})")
            if rules:
                for rule in rules:
                    status_icon = "✅" if rule.enabled else "⬛"
                    with st.expander(f"{status_icon} {rule.rule_name} | Priority: {rule.priority}"):
                        st.write(f"**Trigger:** {rule.trigger_type}")
                        st.write(f"**Enabled:** {rule.enabled}")
                        st.write(f"**Title Template:** {rule.title_template or 'N/A'}")
                        if rule.description_template:
                            st.text_area(
                                "Description Template",
                                rule.description_template,
                                height=100,
                                disabled=True,
                                key=f"rule_desc_{rule.rule_id}",
                            )
                        if rule.notes:
                            st.caption(rule.notes)
            else:
                _empty_state("No Linear issue rules defined.")

            st.divider()
            st.subheader(f"Linked Issues ({len(links)})")
            if links:
                rows = []
                for link in links:
                    rows.append({
                        "Source Type": link.source_type or "",
                        "Source ID": link.source_id or "",
                        "Linear Issue ID": link.linear_issue_id or "",
                        "URL": link.linear_issue_url or "",
                        "Status": link.linear_status or "",
                        "Synced At": str(link.synced_at or ""),
                    })
                st.dataframe(rows, use_container_width=True)
            else:
                _empty_state("No Linear issues linked yet.")
        except Exception as exc:
            st.error(f"Error loading Linear data: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Backup & Recovery
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Backup & Recovery":
    st.title("Backup & Recovery")
    _safe_mode_banner()

    with get_db() as session:
        try:
            backups = backup_service.list_backups(session)
            latest = backup_service.get_latest_backup(session)

            if latest:
                st.success(
                    f"Last successful backup: **{latest.created_at}** | "
                    f"File: `{latest.backup_file_path}` | "
                    f"Size: {(latest.file_size or 0)/1024:.1f} KB"
                )
            else:
                st.warning("No successful backups on record.")

            if st.button("💾 Create Backup Now", type="primary"):
                try:
                    with get_db() as sess2:
                        b = backup_service.create_backup(sess2, backup_type="manual")
                    st.success(
                        f"Backup created! File: `{b.backup_file_path}` | "
                        f"Size: {(b.file_size or 0)/1024:.1f} KB"
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(f"Backup failed: {exc}")

            st.divider()
            st.subheader(f"Backup History ({len(backups)})")
            if not backups:
                _empty_state("No backups yet.")
            else:
                rows = []
                for b in backups:
                    status_icon = {
                        "SUCCESS": "✅",
                        "IN_PROGRESS": "🔄",
                        "FAILED": "🔴",
                    }.get(b.backup_status, "⚪")
                    rows.append({
                        "ID": b.backup_id,
                        "Type": b.backup_type or "",
                        "Status": f"{status_icon} {b.backup_status}",
                        "Created At": str(b.created_at),
                        "File": b.backup_file_path or "",
                        "Size (KB)": f"{(b.file_size or 0)/1024:.1f}",
                        "Error": b.error_message or "",
                    })
                st.dataframe(rows, use_container_width=True)
        except Exception as exc:
            st.error(f"Error loading backup data: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# Page: Settings
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Settings":
    st.title("Settings")
    st.caption("Current configuration loaded from `.env`. Edit `.env` to change settings.")

    cfg = _settings()

    st.subheader("App Mode")
    c1, c2, c3 = st.columns(3)
    c1.metric("Safe Mode", "ON 🔒" if cfg.safe_mode else "OFF 🔓")
    c2.metric("Dry Run", "ON 🧪" if cfg.dry_run else "OFF ⚡")
    c3.metric("Environment", cfg.app_env)

    st.divider()
    st.subheader("Business")
    col1, col2 = st.columns(2)
    with col1:
        st.write(f"**Business Name:** {cfg.business_name}")
        st.write(f"**Owner:** {cfg.owner_name or 'Not set'}")
        st.write(f"**Owner Email:** {cfg.owner_email or 'Not set'}")
        st.write(f"**IRS Mileage Rate:** ${cfg.irs_mileage_rate}/mile")
        st.write(f"**Sales Tax Rate:** {cfg.sales_tax_rate*100:.1f}%")
        st.write(f"**Target Margin:** {cfg.target_margin*100:.0f}%")
    with col2:
        st.write(f"**Max Meals/Week:** {cfg.max_meals_per_week}")
        st.write(f"**Max Orders/Delivery Day:** {cfg.max_orders_per_delivery_day}")
        st.write(f"**Capacity Warning Threshold:** {cfg.capacity_warning_threshold*100:.0f}%")
        st.write(f"**Label Size:** {cfg.label_size}")
        st.write(f"**Label Privacy:** {cfg.label_customer_privacy}")

    st.divider()
    st.subheader("Integration Status")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.write("**Google Sheets**")
        if cfg.google_credentials_configured:
            st.success("✅ Configured")
            st.write(f"Sheet ID: `{cfg.orders_sheet_id[:12]}...`" if cfg.orders_sheet_id else "Sheet ID not set")
        else:
            st.error("❌ Not configured")
            st.caption("Set `GOOGLE_SERVICE_ACCOUNT_JSON` or OAuth credentials in `.env`")
    with col2:
        st.write("**Linear**")
        if cfg.linear_configured:
            st.success("✅ Configured")
            st.write(f"Team ID: `{cfg.linear_team_id[:8]}...`" if cfg.linear_team_id else "")
        else:
            st.error("❌ Not configured")
            st.caption("Set `LINEAR_API_KEY` and `LINEAR_TEAM_ID` in `.env`")
    with col3:
        st.write("**Routing**")
        if cfg.routing_configured:
            st.success(f"✅ {cfg.routing_provider}")
        else:
            st.error(f"❌ {cfg.routing_provider} — missing API key")

    st.divider()
    st.subheader("Database")
    st.write(f"**URL:** `{cfg.database_url}`")
    st.write(f"**Backup Dir:** `{cfg.backup_dir}`")

    st.divider()
    st.subheader("Notifications")
    st.write(f"**Auto-send Emails:** {cfg.auto_send_emails}")
    st.write(f"**Auto-create Linear Issues:** {cfg.auto_create_linear_issues}")

    st.info(
        "To change any setting, edit your `.env` file and restart the Streamlit app.",
        icon="ℹ️",
    )


# ═════════════════════════════════════════════════════════════════════════════
# Page: Processing Errors
# ═════════════════════════════════════════════════════════════════════════════

elif page == "Processing Errors":
    st.title("Processing Errors")

    with get_db() as session:
        try:
            from sqlalchemy import select as sa_select
            errors = list(session.scalars(
                sa_select(ProcessingError).order_by(ProcessingError.created_at.desc())
            ).all())

            open_errors = [e for e in errors if e.status == "OPEN"]
            resolved_errors = [e for e in errors if e.status != "OPEN"]

            c1, c2 = st.columns(2)
            c1.metric("Open Errors", len(open_errors))
            c2.metric("Resolved", len(resolved_errors))

            if not errors:
                st.success("No processing errors on record. System is running cleanly!")
            else:
                st.subheader(f"Open Errors ({len(open_errors)})")
                if not open_errors:
                    st.success("No open errors!")
                else:
                    for err in open_errors:
                        age_days = _days_ago(err.created_at)
                        with st.expander(
                            f"🔴 Error #{err.error_id} — {err.error_type or 'Unknown'} | "
                            f"Source: {err.source or 'N/A'} | {age_days}d ago"
                        ):
                            st.write(f"**Source:** {err.source or 'N/A'}")
                            st.write(f"**Record ID:** {err.record_id or 'N/A'}")
                            st.write(f"**Error Type:** {err.error_type or 'N/A'}")
                            st.write(f"**Created:** {err.created_at}")
                            if err.message:
                                st.error(err.message)
                            if err.linear_issue_id:
                                st.write(f"**Linear Issue:** `{err.linear_issue_id}`")

                            if st.button(f"✅ Mark Resolved #{err.error_id}", key=f"resolve_err_{err.error_id}"):
                                try:
                                    with get_db() as sess2:
                                        target = sess2.get(ProcessingError, err.error_id)
                                        if target:
                                            target.status = "RESOLVED"
                                            target.resolved_at = datetime.utcnow()
                                        sess2.commit()
                                    st.success("Error marked as resolved.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Error: {exc}")

                st.divider()
                st.subheader(f"Resolved Errors ({len(resolved_errors)})")
                if resolved_errors:
                    rows = []
                    for err in resolved_errors:
                        rows.append({
                            "ID": err.error_id,
                            "Type": err.error_type or "",
                            "Source": err.source or "",
                            "Message": (err.message or "")[:80],
                            "Status": err.status,
                            "Resolved At": str(err.resolved_at or ""),
                        })
                    st.dataframe(rows, use_container_width=True)
                else:
                    _empty_state("No resolved errors.")
        except Exception as exc:
            st.error(f"Error loading processing errors: {exc}")
