from pydantic import BaseModel, Field


class PricingInput(BaseModel):
    price: float = Field(..., ge=0.0, description="Unit price in INR")
    quantity: int = Field(..., ge=1, description="Item quantity")
    age: int = Field(..., ge=0, le=120, description="Customer age in years")
    gst_percent: float = Field(default=5.0, ge=0.0, le=28.0, description="GST percentage")


class PricingResult(BaseModel):
    policy_version: str
    customer_status: str
    subtotal: float
    discount_percent: float
    discount_amount: float
    taxable_amount: float
    gst_amount: float
    final_price: float