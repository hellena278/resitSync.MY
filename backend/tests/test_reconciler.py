from decimal import Decimal
import pytest

from backend.app.db import in_memory_db
from backend.app.reconciler import process_reconciliation
from backend.app.schemas import (
    ExtractionStatus,
    ReceiptData,
    ReceiptExtractionResult,
)


@pytest.fixture(autouse=True)
def reset_db():
    """Reset mock database before each test run."""
    in_memory_db.reset()
    yield
    in_memory_db.reset()


def test_auto_match_success():
    """Verify that a valid receipt auto-matches an exact unpaid invoice and sets it to PAID."""
    in_memory_db.invoices.append(
        {
            "id": "inv-001",
            "invoice_no": "INV-2026-001",
            "buyer_name": "Ahmad Tech",
            "total_amount": "1080.00",
            "status": "UNPAID",
        }
    )

    extraction = ReceiptExtractionResult(
        file_hash="HASH_11111",
        status=ExtractionStatus.HIGH_CONFIDENCE,
        data=ReceiptData(
            transaction_ref_no="MBB998877",
            amount=Decimal("1080.00"),
            date="2026-12-11",
            confidence=0.95,
        ),
    )

    status_out, matched_inv, msg = process_reconciliation(
        extraction, db_client=in_memory_db
    )

    assert status_out == "AUTO_MATCHED"
    assert matched_inv is not None
    assert matched_inv["invoice_no"] == "INV-2026-001"
    assert in_memory_db.invoices[0]["status"] == "PAID"


def test_layer1_duplicate_image_rejection():
    """Uploading the exact same file hash twice must trigger Layer 1 rejection."""
    in_memory_db.receipts.append(
        {
            "file_hash": "DUPLICATE_HASH_999",
            "match_status": "AUTO_MATCHED",
        }
    )

    extraction = ReceiptExtractionResult(
        file_hash="DUPLICATE_HASH_999",
        status=ExtractionStatus.HIGH_CONFIDENCE,
        data=ReceiptData(amount=Decimal("100.00"), confidence=0.9),
    )

    status_out, _, msg = process_reconciliation(
        extraction, db_client=in_memory_db
    )

    assert status_out == "REJECTED_DUPLICATE_IMAGE"
    assert "Layer 1 Check Failed" in msg


def test_ambiguous_multiple_matches_flagged_for_review():
    """If 2 unpaid invoices have the exact same total amount, system must queue for human review."""
    in_memory_db.invoices.extend(
        [
            {
                "id": "inv-001",
                "invoice_no": "INV-A",
                "total_amount": "250.00",
                "status": "UNPAID",
            },
            {
                "id": "inv-002",
                "invoice_no": "INV-B",
                "total_amount": "250.00",
                "status": "UNPAID",
            },
        ]
    )

    extraction = ReceiptExtractionResult(
        file_hash="UNIQUE_HASH_222",
        status=ExtractionStatus.HIGH_CONFIDENCE,
        data=ReceiptData(
            amount=Decimal("250.00"),
            date="2026-12-11",
            confidence=0.95,
        ),
    )

    status_out, matched_inv, msg = process_reconciliation(
        extraction, db_client=in_memory_db
    )

    assert status_out == "NEEDS_REVIEW"
    assert matched_inv is None
    assert "Ambiguous match" in msg
