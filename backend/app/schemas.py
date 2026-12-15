from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ExtractionStatus(str, Enum):
    HIGH_CONFIDENCE = "HIGH_CONFIDENCE"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"


class ReceiptData(BaseModel):
    """Pydantic schema passed directly to Gemini Vision to enforce structured JSON output."""

    transaction_ref_no: Optional[str] = Field(
        default=None,
        description="The unique bank transaction or reference number (e.g., MBB12345678, 202612119988).",
    )
    amount: Optional[Decimal] = Field(
        default=None,
        description="Total transfer amount in Malaysian Ringgit (MYR), e.g., 250.00.",
    )
    date: Optional[str] = Field(
        default=None,
        description="Transaction date in ISO format YYYY-MM-DD (e.g., 2026-12-11).",
    )
    bank_name: Optional[str] = Field(
        default=None,
        description="Name of the receiving or issuing bank (e.g., Maybank, CIMB Bank, Public Bank, DuitNow).",
    )
    sender_name: Optional[str] = Field(
        default=None,
        description="Name of the person or entity making the transfer.",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Overall model confidence score between 0.0 (unreadable) and 1.0 (perfect clarity).",
    )

    @field_validator("amount", mode="before")
    @classmethod
    def parse_amount(cls, value):
        """Clean currency strings like 'RM 250.00' or '250.00 MYR' into standard Decimal."""
        if value is None:
            return None
        if isinstance(value, (int, float, str)):
            cleaned = (
                str(value)
                .replace("RM", "")
                .replace("MYR", "")
                .replace(",", "")
                .strip()
            )
            try:
                return Decimal(cleaned)
            except Exception:
                return None
        return value
    
    @field_validator("date", mode="before")
    @classmethod
    def parse_date(cls, value):
        """Ensure date is strictly YYYY-MM-DD; otherwise return None to trigger review."""
        if not value:
            return None
        from datetime import datetime
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y"):
            try:
                return datetime.strptime(str(value).strip(), fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return None



class ReceiptExtractionResult(BaseModel):
    """Final output envelope containing the cryptographic hash, parsed payload, and confidence tag."""

    file_hash: str = Field(
        description="SHA-256 cryptographic checksum of the raw receipt image."
    )
    status: ExtractionStatus = Field(
        description="HIGH_CONFIDENCE (>= 0.85 & complete) or LOW_CONFIDENCE."
    )
    data: ReceiptData
    raw_response: Optional[str] = Field(
        default=None,
        description="Optional raw AI response string for audit logging.",
    )
