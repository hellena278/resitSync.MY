import hashlib
import io
import os
import re
from decimal import Decimal
from typing import Optional, Union

from dotenv import load_dotenv
from PIL import Image

try:
    from backend.app.schemas import (
        ExtractionStatus,
        ReceiptData,
        ReceiptExtractionResult,
    )
except ImportError:
    from schemas import (
        ExtractionStatus,
        ReceiptData,
        ReceiptExtractionResult,
    )

# Load GEMINI_API_KEY from backend/.env if present
load_dotenv("backend/.env")

# Minimum confidence threshold required to pass the automated gate
CONFIDENCE_THRESHOLD = 0.85


def compute_sha256(image_bytes: bytes) -> str:
    """Computes an immutable 64-character SHA-256 hexadecimal checksum of raw image bytes."""
    return hashlib.sha256(image_bytes).hexdigest()


def normalize_transaction_ref(ref_no: str) -> str:
    """Strips hyphens, spaces, and formatting artifacts, returning uppercase reference string."""
    if not ref_no:
        return ""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", str(ref_no))
    return cleaned.upper()


def evaluate_confidence_gate(data: ReceiptData) -> ExtractionStatus:
    """
    Evaluates whether the extracted data passes safety requirements:
    1. Overall AI confidence score >= 0.85
    2. Mandatory fields present (transaction_ref_no, amount, date)
    """
    has_mandatory_fields = (
        bool(data.transaction_ref_no)
        and data.amount is not None
        and data.amount > Decimal("0.00")
        and bool(data.date)
    )
    if data.confidence >= CONFIDENCE_THRESHOLD and has_mandatory_fields:
        return ExtractionStatus.HIGH_CONFIDENCE
    return ExtractionStatus.LOW_CONFIDENCE


def extract_receipt_vision(
    image_input: Union[str, bytes], api_key: Optional[str] = None
) -> ReceiptExtractionResult:
    """
    Main extraction pipeline:
    1. Compute SHA-256 cryptographic hash.
    2. Invoke Gemini 2.5 Flash with Pydantic structured output.
    3. Normalize reference number.
    4. Apply confidence gate and tag payload status.
    """
    # Step 1: Read raw bytes and calculate SHA-256 checksum
    if isinstance(image_input, str):
        with open(image_input, "rb") as f:
            image_bytes = f.read()
    else:
        image_bytes = image_input

    file_hash = compute_sha256(image_bytes)

    # Step 2: Call Gemini Vision Model (or fallback to structured mock for local dev)
    gemini_api_key = api_key or os.environ.get("GEMINI_API_KEY")

    if gemini_api_key:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=gemini_api_key)
            image_pil = Image.open(io.BytesIO(image_bytes))
            image_pil.thumbnail((1600, 1600))  # Shrinks huge photos while keeping text sharp


            prompt = (
                "Extract financial data from this Malaysian bank receipt screenshot. "
                "Identify the transaction reference number, transfer amount in MYR, date (YYYY-MM-DD), "
                "bank name, sender name, and provide your extraction confidence score between 0.0 and 1.0."
            )

            # Request structured output matching the ReceiptData Pydantic schema
            response = None
            last_error = None
            for model_name in ["gemini-3.5-flash-lite", "gemini-3.5-flash"]:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=[image_pil, prompt],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=ReceiptData,
                        ),
                    )
                    break
                except Exception as err:
                    last_error = err

            if response is None:
                raise last_error


            # Parse JSON response into Pydantic model
            extracted_data = ReceiptData.model_validate_json(response.text)
            raw_text = response.text

        except Exception as e:
            print("GEMINI ERROR:", repr(e))
            # Fallback if API fails or credentials error
            extracted_data = ReceiptData(
                transaction_ref_no=None,
                amount=None,
                date=None,
                bank_name=None,
                sender_name=None,
                confidence=0.0,
            )
            raw_text = f"API Call Exception: {str(e)}"
            
    
    elif os.environ.get("APP_ENV", "").lower() == "development":
        # Dev / Offline Fallback mode (only allowed when APP_ENV=development)
        extracted_data = ReceiptData(
            transaction_ref_no="MBB2026121199",
            amount=Decimal("250.00"),
            date="2026-12-11",
            bank_name="Maybank",
            sender_name="Ahmad Tech Solutions",
            confidence=0.95,
        )
        raw_text = "Dev Offline Mode Output"
    else:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Set GEMINI_API_KEY or set APP_ENV=development for local testing."
        )


    # Step 3: Normalize Transaction Reference Number
    if extracted_data.transaction_ref_no:
        extracted_data.transaction_ref_no = normalize_transaction_ref(
            extracted_data.transaction_ref_no
        )

    # Step 4: Evaluate Confidence Gate
    status = evaluate_confidence_gate(extracted_data)

    # Step 5: Construct Final Output Envelope
    return ReceiptExtractionResult(
        file_hash=file_hash,
        status=status,
        data=extracted_data,
        raw_response=raw_text,
    )


if __name__ == "__main__":
    # Test script entrypoint with dummy image bytes
    dummy_bytes = b"FAKE_MAYBANK_RECEIPT_IMAGE_DATA_123"
    result = extract_receipt_vision(dummy_bytes)
    print(f"File SHA-256 Hash: {result.file_hash}")
    print(f"Extraction Status: {result.status.value}")
    print(f"Parsed JSON: {result.data.model_dump_json(indent=2)}")
