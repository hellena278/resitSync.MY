# Testing and Quality Report: ResitSync MY

| | |
|---|---|
| **Version tested** | `0bcbff6` on `2026-12-15` |
| **Unit tests** | 24 / 24 passing (`python -m pytest -v`, `1.11s`) |
| **End-to-end (UAT)** | 4 / 4 passing |
| **Defects found and fixed** | 3 (see section 4) |
| **Stack under test** | FastAPI (Python), Supabase (PostgreSQL), React + TypeScript, Gemini Vision (`gemini-3.5-flash-lite` / `gemini-3.5-flash`) |

## 1. What this testing proves

Each test maps to an invariant rule the system must never break.

| # | Invariant | Covered by |
|---|---|---|
| I1 | An invoice that fails validation never reaches the submission-ready `invoices` table | UAT-1 |
| I2 | A receipt settles an invoice automatically only on an exact match (`confidence >= 0.85`, valid invoice match, and exact MYR amount equal) | UAT-2, UAT-3 |
| I3 | A short, mismatched, or low-confidence payment is never auto-approved and goes to human review | UAT-3 |
| I4 | The same receipt is counted once (idempotent upload via `SHA-256` file hash and normalized reference ID) | UAT-4 |
| I5 | Saved state survives a page reload | UAT-4 |

## 2. End-to-end acceptance tests

| ID | Scenario | Input | Expected | Observed | Status |
|---|---|---|---|---|---|
| UAT-1 | LHDN pre-flight validation | 10-row CSV (`7` valid, `3` invalid: missing address, bad TIN, wrong SST math / invalid state & MSIC) | `7` persisted to `invoices`, `3` quarantined in UI with field-level fix hints (`70%` readiness) | `7` persisted, `3` quarantined | Pass |
| UAT-2 | Exact receipt match | Receipt for `INV-2026-301`, `RM 1,620.00` (`REF202612159988`) | Fields extracted (`>= 0.85`), invoice matched, `UNPAID` -> `PAID`, receipt `AUTO_MATCHED` | Extracted at `99%` confidence; settled as expected | Pass |
| UAT-3 | Partial payment | Receipt for `INV-2026-302`: `RM 1,000.00` against `RM 2,700.00` (`RM 1,700.00` short) | Invoice stays `UNPAID`, receipt routed to `NEEDS_REVIEW` | Extracted at `99%` confidence; routed to `NEEDS_REVIEW` | Pass |
| UAT-4 | Duplicate upload and refresh | Same receipt uploaded twice, then browser refresh | Second upload blocked (`HTTP 409 Conflict`), all saved records remain visible after refresh | Duplicate blocked; state persisted cleanly | Pass |

**Database assertions checked (Supabase PostgreSQL):**
- **UAT-1:** `invoices` table contains the `7` valid rows (`status = UNPAID` via `upsert` on `invoice_no`), while the `3` invalid rows are absent from the database and isolated in the frontend quarantine report.
- **UAT-2:** `INV-2026-301` status updated to `PAID`, with `1` linked row in `receipts` (`match_status = AUTO_MATCHED`).
- **UAT-3:** `INV-2026-302` status remained `UNPAID`, and `receipts` stored the `RM 1,000.00` partial payment with `match_status = NEEDS_REVIEW`.
- **UAT-4:** `receipts` row count remained unchanged after the second upload; duplicate rejected via `SHA-256` `file_hash` and normalized `transaction_ref_no` (`HTTP 409 Conflict`).

## 3. Receipt decision flow

```mermaid
flowchart TD
    A[Receipt uploaded] --> B[Compute SHA-256 hash & extract fields via Gemini Vision]
    B --> C{Duplicate file_hash or transaction_ref_no?}
    C -- yes --> D[HTTP 409 Conflict: Blocked, not counted]
    C -- no --> E{Confidence >= 0.85 & mandatory fields present?}
    E -- no --> F[NEEDS_REVIEW, invoice stays UNPAID]
    E -- yes --> G{Single unpaid invoice found & exact MYR amount match?}
    G -- yes --> H[AUTO_MATCHED, invoice updated to PAID]
    G -- no --> F
```

## 4. Defects found and fixed

| ID | Severity | Symptom | Root cause | Fix | Regression test |
|---|---|---|---|---|---|
| D-1 | High (false rejections) | `3` valid invoices (`INV-2026-302`, `306`, `307`) flagged as errors on first upload | MSIC reference data incomplete (`52299`, `47510`, `28110` missing) | Added the official LHDN codes to `backend/data/msic_codes.json` | `test_valid_msic` (`backend/tests/test_validator.py`) |
| D-2 | High (silent failure) | Every receipt returned blank fields at `0%` confidence, with no error shown in terminal | `backend/.env` not loaded with `override=True`, deprecated model (`gemini-2.5-flash`), and exceptions swallowed silently | Explicit `.env` load (`load_dotenv("backend/.env", override=True)`), exception logging, and fallback loop (`gemini-3.5-flash-lite` -> `gemini-3.5-flash`) | `test_confidence_gate_low_score` & `test_end_to_end_extraction_pipeline` (`backend/tests/test_extractor.py`) |
| D-3 | Medium (state and UX) | Refresh emptied the screen although data was saved in Supabase, and flagged CSV rows vanished right after upload | `App.tsx` did not hydrate `receipts` or `csvReport` on mount, and post-upload fetch overwrote `validation_report` | Added `fetchSavedWorkspace()` on mount via `/api/dashboard/summary` and decoupled post-upload invoice list refresh from `csvReport` | Verified manually via UAT-1 & UAT-4 |

**Note on D-2:** It failed safe. Blank extraction (`0%` confidence) routed receipts to `NEEDS_REVIEW` and nothing was auto-approved, preventing false ledger settlements. The fix made upstream API errors observable and resilient.

## 5. Known limitations

- **LLM extraction variance:** Receipt OCR uses Gemini Vision, so output can vary across noisy or low-resolution photos. Tested on synthetic Malaysian bank receipts, with a strict confidence gate (`CONFIDENCE_THRESHOLD = 0.85`) below which receipts always route to `NEEDS_REVIEW`.
- **No live LHDN sandbox submission:** Validates pre-flight rules against LHDN MyInvois schemas locally; direct API submission to the LHDN sandbox is out of scope for this MVP.
- **Scale & concurrency:** Tested on single-user batches (`10` CSV rows per upload); not yet load-tested for large files or concurrent multi-user uploads.
- **Synthetic test data:** All TINs, BRN/NRICs, and bank receipt screenshots in this repository are synthetic; no real customer PII or financial records are stored.

## 6. Reproduce

```bash
# From repository root (resitSync.MY/)
pip install -r requirements.txt

# Configure backend/.env with GEMINI_API_KEY, SUPABASE_URL, and SUPABASE_KEY (never commit .env)
python -m pytest -v                # Runs all 24 automated tests
```

**UAT fixtures & screenshots:**
- Sample CSV generator & test batch: `frontend/src/App.tsx` (`handleDownloadSampleCsv`) and `backend/data/dirty_invoices.csv`
- Visual UAT evidence: `images/01_csv_quarantine.png`, `images/02_receipt_auto_matched.png`, `images/03_receipt_needs_review.png`
