import os
import tempfile
from typing import Any, Dict, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.app.db import get_supabase_client, in_memory_db
from backend.app.extractor import extract_receipt_vision
from backend.app.reconciler import process_reconciliation
from backend.app.validator import validate_invoice_csv

app = FastAPI(
    title="ResitSync MY — Reconciliation Engine API",
    version="1.0.0",
    description="Backend API linking LHDN CSV Validation and AI Receipt Extraction with Automated Ledger Settlement.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ReviewDecision(BaseModel):
    action: str  # "APPROVE" or "REJECT"
    transaction_ref_no: Optional[str] = None
    amount: Optional[float] = None
    matched_invoice_id: Optional[str] = None

def active_db():
    return get_supabase_client() or in_memory_db

@app.get("/")
def root():
    db = active_db()
    mode = "supabase_live" if hasattr(db, "table") else "in_memory_fallback"
    return {"status": "online", "system": "ResitSync MY Engine v1.0.0", "database": mode}

@app.get("/api/health")
def health_check():
    return {"status": "API is online"}

@app.post("/api/invoices/upload-csv")
async def upload_invoices_csv(file: UploadFile = File(...)) -> Dict[str, Any]:
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Please upload a .csv file.",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    tmp_json_out = tmp_path + ".json"
    tmp_clean_out = tmp_path + "_clean.csv"

    msic_path = os.path.join(os.path.dirname(__file__), "..", "data", "msic_codes.json")
    if not os.path.exists(msic_path):
        msic_path = "backend/data/msic_codes.json"

    report = validate_invoice_csv(
        csv_path=tmp_path,
        msic_json_path=msic_path,
        clean_csv_out=tmp_clean_out,
        errors_json_out=tmp_json_out,
    )

    db = active_db()
    is_supabase = hasattr(db, "table")
    
    if is_supabase:
        paid_res = db.table("invoices").select("invoice_no").eq("status", "PAID").execute()
        paid_invoice_nos = {row["invoice_no"] for row in (paid_res.data or [])}
    else:
        paid_invoice_nos = {i["invoice_no"] for i in db.invoices if i.get("status") == "PAID"}
    
    valid_records = []

    for row in report.get("rows", []):
        if row.get("is_valid"):
            f = row["normalized_fields"]
            if f["invoice_no"] in paid_invoice_nos:
                continue
            record = {
                "invoice_no": f["invoice_no"],
                "buyer_name": f["buyer_name"],
                "tin": f["tin"],
                "brn_nric": f["brn_nric"],
                "address": f["address"],
                "state": f["state"],
                "phone": f["phone"],
                "msic_code": f["msic_code"],
                "subtotal": float(f["subtotal"]),
                "sst_rate": float(f["sst_rate"]),
                "sst_amount": float(f["sst_amount"]),
                "total_amount": float(f["total_amount"]),
                "status": "UNPAID",
            }
            if is_supabase:
                valid_records.append(record)
            elif not any(i["invoice_no"] == record["invoice_no"] for i in db.invoices):
                record["id"] = str(os.urandom(8).hex())
                db.invoices.append(record)

    if is_supabase and valid_records:
        db.table("invoices").upsert(valid_records, on_conflict="invoice_no").execute()

    for p in [tmp_path, tmp_json_out, tmp_clean_out]:
        if os.path.exists(p):
            os.remove(p)

    return {
        "message": "CSV Processed and Invoices Ingested",
        "readiness_score": report["readiness_score"],
        "total_rows": report["total_rows"],
        "valid_count": report["valid_count"],
        "error_count": report["error_count"],
        "validation_report": report,
    }

@app.post("/api/receipts/reconcile")
async def reconcile_receipt(file: UploadFile = File(...)) -> Dict[str, Any]:
    image_bytes = await file.read()
    
    extraction = extract_receipt_vision(image_bytes)
    
    db = active_db()
    image_url = None
    if hasattr(db, "storage"):
        file_ext = file.filename.split(".")[-1] if file.filename and "." in file.filename else "jpg"
        storage_path = f"{extraction.file_hash}.{file_ext}"
        try:
            db.storage.from_("receipt-images").upload(
                path=storage_path,
                file=image_bytes,
                file_options={"content-type": file.content_type or "image/jpeg", "upsert": "true"},
            )
            image_url = db.storage.from_("receipt-images").get_public_url(storage_path)
        except Exception:
            image_url = None

    match_status, matched_invoice, message = process_reconciliation(
        extraction, db_client=db, image_url=image_url
    )

    if match_status.startswith("REJECTED"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)

    return {
        "file_hash": extraction.file_hash,
        "match_status": match_status,
        "extraction_status": extraction.status.value,
        "extracted_data": extraction.data.model_dump(),
        "matched_invoice": matched_invoice,
        "message": message,
    }

@app.patch("/api/receipts/{receipt_id}/review")
def review_queued_receipt(receipt_id: str, payload: ReviewDecision) -> Dict[str, Any]:
    """Human-in-the-loop approval or rejection endpoint for NEEDS_REVIEW receipts."""
    db = active_db()
    if not hasattr(db, "table"):
        raise HTTPException(status_code=501, detail="Review endpoint requires live Supabase connection.")

    if payload.action.upper() == "REJECT":
        res = (
            db.table("receipts")
            .update({"match_status": "REJECTED_DUPLICATE"})
            .eq("id", receipt_id)
            .execute()
        )
        return {"status": "REJECTED_DUPLICATE", "receipt": res.data[0]}

    updates: Dict[str, Any] = {"match_status": "AUTO_MATCHED"}
    if payload.transaction_ref_no:
        updates["transaction_ref_no"] = payload.transaction_ref_no
    if payload.amount is not None:
        updates["amount"] = payload.amount
    if payload.matched_invoice_id:
        updates["matched_invoice_id"] = payload.matched_invoice_id
        db.table("invoices").update({"status": "PAID"}).eq("id", payload.matched_invoice_id).execute()

    res = db.table("receipts").update(updates).eq("id", receipt_id).execute()
    return {"status": "AUTO_MATCHED", "receipt": res.data[0]}

@app.get("/api/dashboard/summary")
def get_dashboard_summary() -> Dict[str, Any]:
    db = active_db()
    if hasattr(db, "table"):
        invoices = db.table("invoices").select("*").order("created_at", desc=True).execute().data
        receipts = db.table("receipts").select("*").order("created_at", desc=True).execute().data
    else:
        invoices = db.invoices
        receipts = db.receipts

    return {
        "total_invoices": len(invoices),
        "paid_invoices": sum(1 for i in invoices if i["status"] == "PAID"),
        "unpaid_invoices": sum(1 for i in invoices if i["status"] == "UNPAID"),
        "total_receipts": len(receipts),
        "auto_matched_receipts": sum(1 for r in receipts if r["match_status"] == "AUTO_MATCHED"),
        "needs_review_receipts": sum(1 for r in receipts if r["match_status"] == "NEEDS_REVIEW"),
        "invoices_list": invoices,
        "receipts_list": receipts,
    }

