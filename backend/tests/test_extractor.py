from decimal import Decimal
import pytest

from backend.app.extractor import (
    compute_sha256,
    evaluate_confidence_gate,
    extract_receipt_vision,
    normalize_transaction_ref,
)
from backend.app.schemas import ExtractionStatus, ReceiptData

def test_sha256_hashing_consistency():
    """Verify that identical image bytes produce exact matching SHA-256 hashes."""
    data_a = b"DUITNOW_RECEIPT_BYTES_001"
    data_b = b"DUITNOW_RECEIPT_BYTES_001"
    data_c = b"DUITNOW_RECEIPT_BYTES_002"

    hash_a = compute_sha256(data_a)
    hash_b = compute_sha256(data_b)
    hash_c = compute_sha256(data_c)

    assert hash_a == hash_b
    assert hash_a != hash_c
    assert len(hash_a) == 64  # SHA-256 produces 64 hex characters

def test_transaction_ref_normalization():
    """Ensure hyphens, lowercase characters, and spaces are normalized."""
    assert normalize_transaction_ref("mbb-1234 56") == "MBB123456"
    assert normalize_transaction_ref("CIMB/9876-5432") == "CIMB98765432"
    assert normalize_transaction_ref("") == ""

def test_confidence_gate_high_pass():
    """Valid receipt with complete fields and score >= 0.85 must yield HIGH_CONFIDENCE."""
    data = ReceiptData(
        transaction_ref_no="MBB12345",
        amount=Decimal("150.00"),
        date="2026-12-11",
        confidence=0.92,
    )
    status = evaluate_confidence_gate(data)
    assert status == ExtractionStatus.HIGH_CONFIDENCE

def test_confidence_gate_low_score():
    """Receipt with score < 0.85 must fail to LOW_CONFIDENCE even if fields exist."""
    data = ReceiptData(
        transaction_ref_no="MBB12345",
        amount=Decimal("150.00"),
        date="2026-12-11",
        confidence=0.75,  # Below 0.85 threshold
    )
    status = evaluate_confidence_gate(data)
    assert status == ExtractionStatus.LOW_CONFIDENCE

def test_confidence_gate_missing_fields():
    """Receipt missing amount or date must fail to LOW_CONFIDENCE despite high score."""
    data = ReceiptData(
        transaction_ref_no="MBB12345",
        amount=None,  # Missing amount
        date="2026-12-11",
        confidence=0.99,
    )
    status = evaluate_confidence_gate(data)
    assert status == ExtractionStatus.LOW_CONFIDENCE

def test_end_to_end_extraction_pipeline():
    """Test full extraction execution returning ReceiptExtractionResult."""
    test_bytes = b"SAMPLE_RECEIPT_PAYLOAD"
    result = extract_receipt_vision(test_bytes)

    assert isinstance(result.file_hash, str)
    assert len(result.file_hash) == 64
    assert result.status in [
        ExtractionStatus.HIGH_CONFIDENCE,
        ExtractionStatus.LOW_CONFIDENCE,
    ]
    assert isinstance(result.data, ReceiptData)
    
def test_currency_and_date_cleaning():
    """Verify RM prefixes, commas, and Malaysian DD/MM/YYYY dates normalize cleanly."""
    data = ReceiptData(
        transaction_ref_no="MBB999",
        amount="RM 1,250.50",
        date="13/12/2026",
        confidence=0.95,
    )
    assert data.amount == Decimal("1250.50")
    assert data.date == "2026-12-13"
