from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd

DEFAULT_SNAPSHOT_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "feature_store" / "customer_features_v1.json"
)


def build_customer_features(
    df: pd.DataFrame,
    feature_version: str = "1.0.0",
) -> pd.DataFrame:
    required = {"price", "quantity", "age"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    out = df.copy()
    out["line_subtotal"] = (out["price"].astype(float) * out["quantity"].astype(int)).round(2)
    out["is_eligible"] = out["age"].astype(int) >= 18
    out["is_senior_eligible"] = (out["age"].astype(int) > 60) & out["is_eligible"]
    out["discount_rate_pct"] = out["is_senior_eligible"].map(lambda x: 20.0 if x else 0.0)
    out["estimated_discount_inr"] = (
        out["line_subtotal"] * (out["discount_rate_pct"] / 100.0)
    ).round(2)
    out["feature_version"] = feature_version
    return out


def save_feature_snapshot(
    features_df: pd.DataFrame,
    output_path: Path = DEFAULT_SNAPSHOT_PATH,
    feature_version: str = "1.0.0",
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "feature_version": feature_version,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "row_count": int(len(features_df)),
        "columns": list(features_df.columns),
        "records": features_df.to_dict(orient="records"),
    }
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    return output_path