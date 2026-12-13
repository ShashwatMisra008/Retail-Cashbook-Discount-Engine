import pandas as pd
import pytest

from pricing_engine.cashbook import RetailCashbook
from pricing_engine.features import build_customer_features
from pricing_engine.rules import evaluate_pricing
from pricing_engine.schemas import PricingInput


def test_senior_discount_applied_above_60() -> None:
    res = evaluate_pricing(PricingInput(price=100.0, quantity=2, age=65, gst_percent=5.0))
    assert res.customer_status == "Eligible"
    assert res.subtotal == 200.0
    assert res.discount_percent == 20.0
    assert res.discount_amount == 40.0
    assert res.taxable_amount == 160.0
    assert res.gst_amount == 8.0
    assert res.final_price == 168.0


def test_age_60_does_not_get_senior_discount() -> None:
    res = evaluate_pricing(PricingInput(price=100.0, quantity=1, age=60, gst_percent=0.0))
    assert res.customer_status == "Eligible"
    assert res.discount_percent == 0.0
    assert res.final_price == 100.0


def test_under_18_not_eligible() -> None:
    res = evaluate_pricing(PricingInput(price=50.0, quantity=2, age=16, gst_percent=0.0))
    assert res.customer_status == "Not Eligible"
    assert res.discount_amount == 0.0
    assert res.final_price == 100.0


def test_invalid_negative_price_raises() -> None:
    with pytest.raises(ValueError):
        PricingInput(price=-10.0, quantity=1, age=30)


def test_cashbook_drawer_reconciliation() -> None:
    cb = RetailCashbook(opening_cash=1000.0)
    cb.record_sale(amount=500.0, payment_mode="Cash", customer_age=40)
    cb.record_sale(amount=300.0, payment_mode="UPI", customer_age=68)
    cb.record_cash_movement("Cash Out", amount=150.0, payment_mode="Cash", note="Packaging")

    summary = cb.summary()
    assert summary["sales_total"] == 800.0
    assert summary["cash_sales"] == 500.0
    assert summary["upi_sales"] == 300.0
    assert summary["expected_drawer_cash"] == 1350.0


def test_feature_builder_columns() -> None:
    df = pd.DataFrame([{"price": 200.0, "quantity": 2, "age": 70}])
    out = build_customer_features(df, feature_version="1.0.0")
    assert out.loc[0, "is_senior_eligible"]
    assert out.loc[0, "estimated_discount_inr"] == 80.0