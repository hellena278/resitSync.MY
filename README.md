# ResitSync.MY
[![ResitSync CI](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml/badge.svg)](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml)

**Pre-flight LHDN e-Invoice validator and AI-assisted bank receipt reconciler for Malaysian SMEs..**

## Why? -> Solved Problem & Saved Time
Malaysian businesses lose hours fixing rejected LHDN e-Invoices and matching WhatsApp transfer screenshots manually. **ResitSync.MY** catches invoice mistakes before tax submission and uses AI to read receipts, settle exact matches, and route exceptions for human review.

### Before vs. After ResitSync.MY
* **Checking LHDN Invoices:** Replaces manual row-by-row TIN, MSIC, address, and SST checks with automated validation in under 1 second *(estimated, not benchmarked)*, saving valid rows as `UNPAID` and isolating broken rows with fix hints.
* **Matching Bank Receipts:** Replaces manual screenshot data entry with AI Vision extraction, cutting matching from 3–5 minutes per receipt to a few seconds *(estimated, not benchmarked)* and marking exact matches `PAID`.
* **Catching Short Payments:** Holds mismatched or blurry receipts in a **Needs Review** queue while keeping the invoice `UNPAID` until a manager approves.
* **Blocking Duplicate Receipts:** Blocks exact duplicate files (`SHA-256`) and repeated reference numbers immediately (`HTTP 409`).

## Status

Demo-grade, with synthetic data only. Actively improving.

| Area | Status |
| :--- | :--- |
| CSV validation and quarantine | Done |
| Receipt extraction and matching | Done (demo) |
| Conditional settlement and DB guards | In progress |
| Atomic settlement and audit log | Planned |
| Login and row-level security | Planned |
| Accuracy benchmark & MyInvois sandbox | Planned |

See [ROADMAP.md](ROADMAP.md) for the full upgrade plan.


## Demo
**Sample Test Run (`10-row invoice file` + `bank receipt screenshots`) -> Result:**
* **Invoice Pre-Check:** `7` valid invoices saved as `UNPAID`; `3` broken rows caught and quarantined with fix hints (`70%` validation pass rate).
* **Exact Receipt (`INV-2026-301`, `RM 1,620.00`):** Read at `99%` AI confidence and settled automatically (`AUTO_MATCHED` -> `PAID`).
* **Short Payment (`INV-2026-302`, `RM 1,000.00` vs `RM 2,700.00`):** Held in the **Needs Review** queue; duplicate uploads blocked.

### 1. LHDN Invoice Pre-Check & Error Quarantine
![CSV Validation Quarantine](images/01_csv_quarantine.png)

### 2. Automatic Bank Receipt Matching (`AUTO_MATCHED`)
![Receipt Auto Matched](images/02_receipt_auto_matched.png)

### 3. Short Payment Review Queue (`NEEDS_REVIEW`)
![Receipt Needs Review](images/03_receipt_needs_review.png)

> **[View Full Testing & Quality Check Report](UAT_TEST_REPORT.md)**

## How it works

```mermaid
flowchart LR
    A[Upload Invoice CSV] --> B[Pre-Flight Rule Check<br/>TIN / MSIC / SST Math]
    B -->|Valid Rows| C[(Saved to Database<br/>Status: UNPAID)]
    B -->|Invalid Rows| D[Quarantined Errors List]

    E[Upload Bank Receipt] --> F[Duplicate Check + AI Reader]
    F -->|High Confidence & Exact Amount| G[Auto-Matched -> PAID]
    F -->|Wrong Amount or Blurry| H[Needs Review Queue]
    F -->|Duplicate File or Ref| I[Duplicate Blocked]
```

1. **Checks Invoice Files Early:** Scans uploaded CSVs for valid LHDN TINs, 5-digit MSIC codes, buyer details, and `Decimal` SST math.
2. **Separates Clean vs. Broken Rows:** Upserts valid unpaid invoices into Supabase without overwriting already-`PAID` records, while listing broken rows with fix tips.
3. **Blocks Duplicate Receipts:** Checks every uploaded image's `SHA-256` hash and normalized bank reference number so exact duplicate files and repeated reference numbers are blocked.
4. **Reads Receipt Screenshots with AI:** Uses Google Gemini Vision (with automatic backup model fallback) to extract bank name, reference ID, date, and MYR amount.
5. **Auto-Settles or Flags for Review:** Marks an invoice `PAID` only when AI confidence is `>= 85%` and the RM amount matches exactly; sends mismatches or unclear images to **Needs Review**.

## Quick start

```bash
# 1. Clone repo and install Python packages
git clone https://github.com/hellena278/resitSync.MY.git
cd resitSync.MY
pip install -r requirements.txt

# 2. Create database tables in Supabase
# Paste and run backend/schema.sql inside your Supabase SQL Editor

# 3. Configure environment variables
cp backend/.env.example backend/.env
# Fill in GEMINI_API_KEY, SUPABASE_URL, and SUPABASE_KEY inside backend/.env

# 4. Start the backend server (port 8000)
uvicorn backend.main:app --reload --port 8000

# 5. Start the web dashboard (port 5173) in a second terminal
cd frontend && npm install && npm run dev
```

## Validation rules
* **Rule A — Customer Tax ID (TIN):** Must match valid LHDN Individual (`IG...`), Company (`C...`), or General Public (`EI...`) formats.
* **Rule B — Industry Code (MSIC):** Must be a valid 5-digit code listed in `backend/data/msic_codes.json`.
* **Rule C — Required Buyer Details:** Buyer name, registration/IC number, address, state, and phone cannot be blank.
* **Rule D — SST Tax Math:** Accepts any numeric SST percentage rate where `Subtotal × (Rate / 100)` equals `SST Amount` and `Subtotal + SST` equals `Total Amount` within `RM 0.01`.
* **Rule E — Batch Uniqueness:** Prevents duplicate invoice numbers inside the same CSV file.
* **Rule F — State & Phone Format:** State must be a valid Malaysian state/territory, and phone must follow `01...` or `+60...` format.
* **Gate G — Receipt Safety Check:** Blocks exact duplicate files (`SHA-256`) and repeated reference numbers (`HTTP 409`), and requires `>= 85%` AI confidence plus an exact RM amount match.

## Project structure
* `.github/workflows/`: Automated GitHub CI workflow running 25 quality checks on push
* `backend/`: FastAPI server, validator, AI receipt extractor, reconciler, MSIC lookup, `schema.sql`, and `.env.example`
* `frontend/`: React + TypeScript + Vite dashboard for CSV quarantine and receipt review
* `images/`: UI proof screenshots
* `README.md`, `UAT_TEST_REPORT.md`, `requirements.txt`, `LICENSE`: Documentation, test report, dependencies, and MIT license

## Testing
* **Automated Quality Checks:** Runs **25 automated tests** via GitHub Actions on every push to verify tax math, `PAID`-invoice protection, duplicate blocking, and API routes.

```bash
APP_ENV=development python -m pytest -v
```

## Demo scope
* **Single-user MVP:** No user login or role-based access control yet.
* **Synthetic data only:** All sample invoices, TINs, and bank receipts are synthetic test fixtures.
* **Not production-ready:** Built as a functional portfolio prototype; requires authentication, Row-Level Security (RLS), and live LHDN MyInvois API integration before commercial use.

## Limitations and roadmap
* **Staff Logins & Permissions:** Add Supabase Auth with Clerk vs. Finance Manager approval roles.
* **Multi-Invoice Payments:** Extend reconciliation to support lump-sum transfers covering multiple invoices.
* **Direct WhatsApp & LHDN Sync:** Connect WhatsApp Business webhooks and live LHDN MyInvois submission APIs.

## License
MIT License — see [LICENSE](LICENSE).
