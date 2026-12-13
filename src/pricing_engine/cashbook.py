from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal

import pandas as pd

PaymentMode = Literal["Cash", "UPI", "Card"]
EntryType = Literal["Sale", "Cash In", "Cash Out"]


@dataclass
class CashbookEntry:
    timestamp: str
    entry_type: EntryType
    payment_mode: PaymentMode
    amount: float
    customer_age: int | None
    discount_applied: float
    gst_amount: float
    note: str


class RetailCashbook:
    def __init__(self, opening_cash: float = 0.0) -> None:
        if opening_cash < 0:
            raise ValueError("Opening cash cannot be negative.")
        self.opening_cash = round(opening_cash, 2)
        self.entries: list[CashbookEntry] = []

    def record_sale(
        self,
        amount: float,
        payment_mode: PaymentMode,
        customer_age: int,
        discount_applied: float = 0.0,
        gst_amount: float = 0.0,
        note: str = "Counter sale",
    ) -> CashbookEntry:
        if amount <= 0:
            raise ValueError("Sale amount must be greater than zero.")
        entry = CashbookEntry(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            entry_type="Sale",
            payment_mode=payment_mode,
            amount=round(amount, 2),
            customer_age=customer_age,
            discount_applied=round(discount_applied, 2),
            gst_amount=round(gst_amount, 2),
            note=note.strip() or "Counter sale",
        )
        self.entries.append(entry)
        return entry

    def record_cash_movement(
        self,
        entry_type: Literal["Cash In", "Cash Out"],
        amount: float,
        payment_mode: PaymentMode = "Cash",
        note: str = "",
    ) -> CashbookEntry:
        if amount <= 0:
            raise ValueError("Movement amount must be greater than zero.")
        default_note = "Petty cash top-up" if entry_type == "Cash In" else "Counter expense / payout"
        entry = CashbookEntry(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            entry_type=entry_type,
            payment_mode=payment_mode,
            amount=round(amount, 2),
            customer_age=None,
            discount_applied=0.0,
            gst_amount=0.0,
            note=note.strip() or default_note,
        )
        self.entries.append(entry)
        return entry

    def to_dataframe(self) -> pd.DataFrame:
        if not self.entries:
            return pd.DataFrame(
                columns=[
                    "timestamp",
                    "entry_type",
                    "payment_mode",
                    "amount",
                    "customer_age",
                    "discount_applied",
                    "gst_amount",
                    "note",
                ]
            )
        return pd.DataFrame([asdict(item) for item in self.entries])

    def summary(self) -> dict[str, float]:
        df = self.to_dataframe()
        sales_total = float(df.loc[df["entry_type"] == "Sale", "amount"].sum()) if not df.empty else 0.0
        cash_in_total = float(df.loc[df["entry_type"] == "Cash In", "amount"].sum()) if not df.empty else 0.0
        cash_out_total = float(df.loc[df["entry_type"] == "Cash Out", "amount"].sum()) if not df.empty else 0.0

        cash_sales = (
            float(df.loc[(df["entry_type"] == "Sale") & (df["payment_mode"] == "Cash"), "amount"].sum())
            if not df.empty
            else 0.0
        )
        upi_sales = (
            float(df.loc[(df["entry_type"] == "Sale") & (df["payment_mode"] == "UPI"), "amount"].sum())
            if not df.empty
            else 0.0
        )
        card_sales = (
            float(df.loc[(df["entry_type"] == "Sale") & (df["payment_mode"] == "Card"), "amount"].sum())
            if not df.empty
            else 0.0
        )
        cash_in_cash = (
            float(df.loc[(df["entry_type"] == "Cash In") & (df["payment_mode"] == "Cash"), "amount"].sum())
            if not df.empty
            else 0.0
        )
        cash_out_cash = (
            float(df.loc[(df["entry_type"] == "Cash Out") & (df["payment_mode"] == "Cash"), "amount"].sum())
            if not df.empty
            else 0.0
        )

        expected_drawer_cash = round(
            self.opening_cash + cash_sales + cash_in_cash - cash_out_cash,
            2,
        )
        net_collections = round(sales_total + cash_in_total - cash_out_total, 2)

        return {
            "opening_cash": round(self.opening_cash, 2),
            "sales_total": round(sales_total, 2),
            "cash_in_total": round(cash_in_total, 2),
            "cash_out_total": round(cash_out_total, 2),
            "cash_sales": round(cash_sales, 2),
            "upi_sales": round(upi_sales, 2),
            "card_sales": round(card_sales, 2),
            "expected_drawer_cash": expected_drawer_cash,
            "net_collections": net_collections,
        }