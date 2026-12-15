from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from backend.app.db import in_memory_db
from backend.app.extractor import compute_sha256
from backend.app.schemas import (
    ExtractionStatus,
    ReceiptData,
    ReceiptExtractionResult,
)
from backend.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def isolate_api_db(monkeypatch):
    """Force API tests to use isolated in-memory DB so live Supabase stays untouched."""
    in_memory_db.reset()
    monkeypatch.setattr("backend.main.active_db", lambda: in_memory_db)
    yield
    in_memory_db.reset()

def test_api_root_health():
    """Verify GET / returns 200 OK and online status."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_api_upload_csv_success_and_invalid_type():
    """Verify valid CSV ingestion and 400 rejection on non-CSV files."""
    bad_res = client.post(
        "/api/invoices/upload-csv",
        files={"file": ("receipt.jpg", b"not-a-csv", "image/jpeg")},
    )
    assert bad_res.status_code == 400

    csv_content = (
        "invoice_no,buyer_name,tin,brn_nric,address,state,phone,msic_code,subtotal,sst_rate,sst_amount,total_amount\n"
        "INV-API-001,Paka Tech Sdn Bhd,C25849102030,202201001234,Lot 10 Paka,Terengganu,0199887766,62010,1000.00,8,80.00,1080.00\n"
    ).encode("utf-8")

    ok_res = client.post(
        "/api/invoices/upload-csv",
        files={"file": ("batch.csv", csv_content, "text/csv")},
    )
    assert ok_res.status_code == 200
    body = ok_res.json()
    assert body["valid_count"] == 1
    assert body["readiness_score"] == 100.0

def test_api_reconcile_and_duplicate_conflict(monkeypatch):
    """Verify receipt auto-matching, dashboard summary update, and 409 duplicate block."""
    in_memory_db.invoices.append(
        {
            "id": "inv-api-250",
            "invoice_no": "INV-2026-250",
            "buyer_name": "Kerteh Cafe",
            "total_amount": "250.00",
            "status": "UNPAID",
        }
    )

    def fake_extractor(img_bytes):
        return ReceiptExtractionResult(
            file_hash=compute_sha256(img_bytes),
            status=ExtractionStatus.HIGH_CONFIDENCE,
            data=ReceiptData(
                transaction_ref_no="MBB2026121499",
                amount=Decimal("250.00"),
                date="2026-12-14",
                bank_name="Maybank",
                sender_name="Kerteh Cafe",
                confidence=0.96,
            ),
        )

    monkeypatch.setattr("backend.main.extract_receipt_vision", fake_extractor)

    # 1. First upload must auto-match RM 250.00 and settle invoice to PAID
    res1 = client.post(
        "/api/receipts/reconcile",
        files={"file": ("maybank_slip.jpg", b"UNIQUE_SLIP_BYTES_999", "image/jpeg")},
    )
    assert res1.status_code == 200
    assert res1.json()["match_status"] == "AUTO_MATCHED"

    # 2. Dashboard summary must reflect 1 paid invoice and 1 auto-matched receipt
    summary = client.get("/api/dashboard/summary").json()
    assert summary["paid_invoices"] == 1
    assert summary["auto_matched_receipts"] == 1

    # 3. Uploading the exact same image bytes again must fail with HTTP 409 Conflict
    res2 = client.post(
        "/api/receipts/reconcile",
        files={"file": ("maybank_slip.jpg", b"UNIQUE_SLIP_BYTES_999", "image/jpeg")},
    )
    assert res2.status_code == 409
def test_csv_upload_does_not_overwrite_paid_invoice():
    in_memory_db.invoices.clear()
    in_memory_db.invoices.append({
        "id": "paid-001",
        "invoice_no": "INV-2026-301",
        "buyer_name": "Paka Offshore Marine Sdn Bhd",
        "total_amount": 1620.00,
        "status": "PAID",
    })

    csv_content = (
        "invoice_no,buyer_name,tin,brn_nric,address,state,phone,msic_code,subtotal,sst_rate,sst_amount,total_amount\n"
        "INV-2026-301,Paka Offshore Marine Sdn Bhd,C28910451020,202101004512,Lot 14 Paka,Terengganu,0199823411,62010,1500.00,8,120.00,1620.00\n"
    )
    res = client.post(
        "/api/invoices/upload-csv",
        files={"file": ("reupload.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200
    inv = next(i for i in in_memory_db.invoices if i["invoice_no"] == "INV-2026-301")
    assert inv["status"] == "PAID"
