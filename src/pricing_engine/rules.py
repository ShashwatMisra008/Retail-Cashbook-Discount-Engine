from pathlib import Path
from typing import Any

import yaml

from pricing_engine.schemas import PricingInput, PricingResult

DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[2] / "config" / "pricing_policy.yaml"


def load_policy(policy_path: Path = DEFAULT_POLICY_PATH) -> dict[str, Any]:
    with policy_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError("Invalid pricing policy YAML structure.")
    return data


def evaluate_pricing(
    payload: PricingInput,
    policy: dict[str, Any] | None = None,
) -> PricingResult:
    cfg = policy or load_policy()
    eligibility_min_age = int(cfg.get("eligibility_min_age", 18))
    senior_min_age = int(cfg.get("senior_min_age", 60))
    senior_discount_percent = float(cfg.get("senior_discount_percent", 20.0))
    policy_version = str(cfg.get("policy_version", "2.0.0"))

    status = "Eligible" if payload.age >= eligibility_min_age else "Not Eligible"
    subtotal = round(payload.price * payload.quantity, 2)

    discount_percent = (
        senior_discount_percent
        if (payload.age > senior_min_age and status == "Eligible")
        else 0.0
    )
    discount_amount = round(subtotal * (discount_percent / 100.0), 2)
    taxable_amount = round(max(subtotal - discount_amount, 0.0), 2)
    gst_amount = round(taxable_amount * (payload.gst_percent / 100.0), 2)
    final_price = round(taxable_amount + gst_amount, 2)

    return PricingResult(
        policy_version=policy_version,
        customer_status=status,
        subtotal=subtotal,
        discount_percent=discount_percent,
        discount_amount=discount_amount,
        taxable_amount=taxable_amount,
        gst_amount=gst_amount,
        final_price=final_price,
    )