import uuid
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from backend.app.schemas import ExtractionStatus, ReceiptExtractionResult

def process_reconciliation(
    extraction: ReceiptExtractionResult,
    db_client: Any = None,
    image_url: Optional[str] = None,
) -> Tuple[str, Optional[Dict[str, Any]], str]:
    """
    Production Reconciliation Engine:
    Automatically routes to live Supabase PostgreSQL when a Supabase Client is passed,
    or falls back to InMemoryDatabase for fast offline Pytest execution.
    """
    data = extraction.data
    file_hash = extraction.file_hash

    if db_client is None:
        from backend.app.db import get_supabase_client, in_memory_db
        db = get_supabase_client() or in_memory_db
    else:
        db = db_client

    # Detect if we are talking to live Supabase (has .table method) or in-memory mock
    is_supabase = hasattr(db, "table")

    # --- LAYER 1 FRAUD CHECK: Duplicate Image SHA-256 Hash ---
    if is_supabase:
        existing_hash = db.table("receipts").select("id").eq("file_hash", file_hash).execute().data
    else:
        existing_hash = [r for r in db.receipts if r["file_hash"] == file_hash]

    if existing_hash:
        return (
            "REJECTED_DUPLICATE_IMAGE",
            None,
            "Layer 1 Check Failed: Receipt image file has already been uploaded.",
        )

    # --- LAYER 2 FRAUD CHECK: Reused Transaction Reference Number ---
    if data.transaction_ref_no:
        if is_supabase:
            existing_ref = (
                db.table("receipts")
                .select("id")
                .eq("transaction_ref_no", data.transaction_ref_no)
                .neq("match_status", "REJECTED_DUPLICATE")
                .execute()
                .data
            )
        else:
            existing_ref = [
                r for r in db.receipts
                if r.get("transaction_ref_no") == data.transaction_ref_no
                and r.get("match_status") == "AUTO_MATCHED"
            ]

        if existing_ref:
            return (
                "REJECTED_REUSED_REF",
                None,
                f"Layer 2 Check Failed: Transaction Ref '{data.transaction_ref_no}' already redeemed.",
            )

    # --- MATCHING ALGORITHM (±RM0.05 Tolerance) ---
    matched_invoice = None
    match_status = "NEEDS_REVIEW"
    message = "Receipt queued for human review due to ambiguous amount or low confidence."

    if extraction.status == ExtractionStatus.HIGH_CONFIDENCE and data.amount is not None:
        receipt_amount = Decimal(str(data.amount))
        candidate_matches: List[Dict[str, Any]] = []

        if is_supabase:
            amt_float = float(receipt_amount)
            candidate_matches = (
                db.table("invoices")
                .select("*")
                .eq("status", "UNPAID")
                .gte("total_amount", round(amt_float - 0.05, 2))
                .lte("total_amount", round(amt_float + 0.05, 2))
                .execute()
                .data
            )
        else:
            for inv in db.invoices:
                if inv["status"] == "UNPAID":
                    inv_total = Decimal(str(inv["total_amount"]))
                    if abs(inv_total - receipt_amount) <= Decimal("0.05"):
                        candidate_matches.append(inv)

        if len(candidate_matches) == 1:
            matched_invoice = candidate_matches[0]
            matched_invoice["status"] = "PAID"
            match_status = "AUTO_MATCHED"
            message = f"Successfully auto-matched and settled Invoice #{matched_invoice['invoice_no']}."
            if is_supabase:
                db.table("invoices").update({"status": "PAID"}).eq("id", matched_invoice["id"]).execute()
        elif len(candidate_matches) > 1:
            match_status = "NEEDS_REVIEW"
            message = f"Ambiguous match: Found {len(candidate_matches)} unpaid invoices with matching amount."

    # --- SAVE RECEIPT & AUDIT LOG ---
    receipt_record = {
        "file_hash": file_hash,
        "image_url": image_url,
        "transaction_ref_no": data.transaction_ref_no,
        "amount": float(data.amount) if data.amount else None,
        "date": data.date,
        "bank_name": data.bank_name,
        "sender_name": data.sender_name,
        "confidence": data.confidence,
        "extraction_status": extraction.status.value,
        "match_status": match_status,
        "matched_invoice_id": matched_invoice["id"] if matched_invoice else None,
    }

    if is_supabase:
        try:
            saved = db.table("receipts").insert(receipt_record).execute().data[0]
        except Exception as e:
            if "23505" in str(e) or "duplicate key" in str(e).lower():
                return (
                    "REJECTED_DUPLICATE_IMAGE",
                    None,
                    "Database Atomic Lock: Duplicate receipt hash or reference blocked.",
                )
            raise

        db.table("audit_logs").insert(
            {
                "event_type": f"RECEIPT_{match_status}",
                "invoice_id": matched_invoice["id"] if matched_invoice else None,
                "receipt_id": saved["id"],
                "details": {"message": message, "confidence": data.confidence},
                }
        ).execute()
    else:
        receipt_record["id"] = str(uuid.uuid4())
        db.receipts.append(receipt_record)

    return match_status, matched_invoice, message
