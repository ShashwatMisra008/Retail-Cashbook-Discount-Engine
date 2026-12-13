import pandas as pd
import streamlit as st

from pricing_engine.cashbook import PaymentMode, RetailCashbook
from pricing_engine.features import build_customer_features, save_feature_snapshot
from pricing_engine.rules import evaluate_pricing, load_policy
from pricing_engine.schemas import PricingInput

st.set_page_config(
    page_title="Retail Counter Cashbook & Billing",
    page_icon="🧾",
    layout="wide",
)

policy = load_policy()

if "cashbook" not in st.session_state:
    st.session_state.cashbook = RetailCashbook(opening_cash=2000.0)

cashbook: RetailCashbook = st.session_state.cashbook

st.markdown("## Retail Counter Cashbook & Senior Discount Engine")
st.caption(
    f"Policy v{policy.get('policy_version', '2.0.0')} • "
    f"Eligibility: Age {policy.get('eligibility_min_age', 18)}+ • "
    f"Senior Discount: {policy.get('senior_discount_percent', 20.0)}% (Age > {policy.get('senior_min_age', 60)})"
)

tab_billing, tab_cashbook, tab_features = st.tabs(
    ["Counter Billing", "Cashbook & Drawer", "Feature Store Batch"]
)

# --- TAB 1: COUNTER BILLING ---
with tab_billing:
    left_col, right_col = st.columns([1.15, 1], gap="large")

    with left_col:
        st.subheader("New Bill Entry")
        c1, c2 = st.columns(2)
        with c1:
            unit_price = st.number_input("Unit Price (₹)", min_value=0.0, value=250.0, step=10.0)
            customer_age = st.number_input("Customer Age", min_value=0, max_value=120, value=64, step=1)
        with c2:
            quantity = st.number_input("Quantity", min_value=1, value=2, step=1)
            payment_mode: PaymentMode = st.selectbox(
                "Payment Mode",
                options=["Cash", "UPI", "Card"],
                index=0,
            )

        gst_rate = st.slider(
            "GST Rate (%)",
            min_value=0.0,
            max_value=28.0,
            value=float(policy.get("default_gst_percent", 5.0)),
            step=0.5,
        )
        bill_note = st.text_input("Bill / Item Note", value="Counter invoice")

        payload = PricingInput(
            price=float(unit_price),
            quantity=int(quantity),
            age=int(customer_age),
            gst_percent=float(gst_rate),
        )
        result = evaluate_pricing(payload, policy=policy)

        if st.button("Post Bill to Cashbook", type="primary", use_container_width=True):
            if unit_price <= 0:
                st.error("Enter a unit price greater than ₹0.00 before posting a bill.")
            else:
                cashbook.record_sale(
                    amount=result.final_price,
                    payment_mode=payment_mode,
                    customer_age=int(customer_age),
                    discount_applied=result.discount_amount,
                    gst_amount=result.gst_amount,
                    note=bill_note,
                )
                st.success(f"Posted ₹{result.final_price:,.2f} ({payment_mode}) to cashbook.")

    with right_col:
        st.subheader("Live Bill Breakdown")
        m1, m2 = st.columns(2)
        m1.metric("Customer Status", result.customer_status)
        m2.metric(
            "Final Payable",
            f"₹{result.final_price:,.2f}",
            delta=f"-₹{result.discount_amount:,.2f} discount" if result.discount_amount > 0 else "No discount",
        )

        breakdown_df = pd.DataFrame(
            {
                "Component": ["Subtotal", "Discount", "Taxable Value", "GST", "Final Payable"],
                "Amount (₹)": [
                    f"₹{result.subtotal:,.2f}",
                    f"-₹{result.discount_amount:,.2f} ({result.discount_percent:.0f}%)",
                    f"₹{result.taxable_amount:,.2f}",
                    f"+₹{result.gst_amount:,.2f} ({gst_rate:.1f}%)",
                    f"₹{result.final_price:,.2f}",
                ],
            }
        )
        st.dataframe(breakdown_df, hide_index=True, use_container_width=True)

# --- TAB 2: CASHBOOK & DRAWER ---
with tab_cashbook:
    st.subheader("Shift Cashbook & Drawer Reconciliation")

    ctrl1, ctrl2, ctrl3 = st.columns([1, 1.2, 1.2], gap="medium")
    with ctrl1:
        new_opening = st.number_input(
            "Opening Drawer Cash (₹)",
            min_value=0.0,
            value=float(cashbook.opening_cash),
            step=100.0,
        )
        if new_opening != cashbook.opening_cash:
            cashbook.opening_cash = round(float(new_opening), 2)

    with ctrl2:
        move_type = st.selectbox("Cash Movement Type", options=["Cash In", "Cash Out"])
        move_mode: PaymentMode = st.selectbox("Movement Mode", options=["Cash", "UPI", "Card"], key="move_mode")

    with ctrl3:
        move_amount = st.number_input("Movement Amount (₹)", min_value=0.0, value=0.0, step=50.0)
        move_note = st.text_input("Reason / Voucher Note", placeholder="e.g., Tea/snacks or change float")

    if st.button("Record Cash Movement", use_container_width=True):
        if move_amount <= 0:
            st.warning("Enter an amount greater than ₹0.00 to record a movement.")
        else:
            cashbook.record_cash_movement(
                entry_type=move_type,  # type: ignore[arg-type]
                amount=float(move_amount),
                payment_mode=move_mode,
                note=move_note,
            )
            st.success(f"Recorded {move_type} of ₹{move_amount:,.2f}.")

    stats = cashbook.summary()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Sales", f"₹{stats['sales_total']:,.2f}")
    k2.metric("Cash In", f"₹{stats['cash_in_total']:,.2f}")
    k3.metric("Cash Out", f"₹{stats['cash_out_total']:,.2f}")
    k4.metric("Expected Cash in Drawer", f"₹{stats['expected_drawer_cash']:,.2f}")

    mode_df = pd.DataFrame(
        {
            "Payment Mode": ["Cash Sales", "UPI Sales", "Card Sales"],
            "Amount (₹)": [stats["cash_sales"], stats["upi_sales"], stats["card_sales"]],
        }
    )
    chart_col, recon_col = st.columns([1.2, 1], gap="large")
    with chart_col:
        st.markdown("**Sales by Payment Mode**")
        st.bar_chart(mode_df.set_index("Payment Mode"))

    with recon_col:
        st.markdown("**End-of-Shift Count Check**")
        counted_cash = st.number_input(
            "Physical Cash Counted in Drawer (₹)",
            min_value=0.0,
            value=float(stats["expected_drawer_cash"]),
            step=10.0,
        )
        variance = round(float(counted_cash) - stats["expected_drawer_cash"], 2)
        if variance == 0:
            st.success("Drawer balanced (₹0.00 variance).")
        elif variance > 0:
            st.warning(f"Drawer overage: +₹{variance:,.2f}")
        else:
            st.error(f"Drawer shortage: -₹{abs(variance):,.2f}")

    ledger_df = cashbook.to_dataframe()
    st.markdown("**Cashbook Ledger**")
    st.dataframe(ledger_df, use_container_width=True)

    if not ledger_df.empty:
        csv_bytes = ledger_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Cashbook CSV",
            data=csv_bytes,
            file_name="retail_cashbook_ledger.csv",
            mime="text/csv",
        )

# --- TAB 3: FEATURE STORE BATCH ---
with tab_features:
    st.subheader("Customer & Billing Feature Snapshot")
    sample_df = pd.DataFrame(
        [
            {"customer_id": "C001", "price": 450.0, "quantity": 1, "age": 67},
            {"customer_id": "C002", "price": 180.0, "quantity": 3, "age": 29},
            {"customer_id": "C003", "price": 120.0, "quantity": 2, "age": 15},
            {"customer_id": "C004", "price": 600.0, "quantity": 1, "age": 60},
        ]
    )
    featured_df = build_customer_features(sample_df, feature_version="1.0.0")
    st.dataframe(featured_df, use_container_width=True)

    if st.button("Save Feature Snapshot (JSON)"):
        saved_path = save_feature_snapshot(featured_df, feature_version="1.0.0")
        st.success(f"Snapshot saved to `{saved_path}`.")