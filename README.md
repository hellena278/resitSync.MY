# ResitSync.MY

[![ResitSync CI](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml/badge.svg)](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml)

ResitSync.MY is a demo project exploring how a small business could reduce manual work when checking customer payment receipts against outstanding invoices.

- **Problem**: Malaysian SMEs risk LHDN e-Invoice rejections and duplicate payment claims when manually reconciling CSV invoices against bank transfer receipts.
- **Solution**: An automated ingestion and reconciliation pipeline featuring pre-flight CSV quarantine, SHA-256 + transaction-reference deduplication, and human-in-the-loop review routing (NEEDS_REVIEW).
---

## What the current prototype does

1. Accepts invoice records through a CSV upload.
2. Runs selected field and data checks on the uploaded invoice rows.
3. Saves valid invoice rows to the configured database.
4. Accepts a receipt image through a manual upload.
5. Uses Gemini Vision to extract visible receipt details.
6. Checks for an already-uploaded image hash and a reused transaction reference.
7. Compares the extracted receipt amount with unpaid invoice totals.
8. Marks a single qualifying amount match as `PAID`; otherwise, the receipt can be placed in `NEEDS_REVIEW`.

**Important limitations:** The automatic matching logic is primarily amount-based (with a small tolerance). A matching amount does not prove that the funds have cleared into the business bank account. A receipt image is not bank confirmation.

## Current implementation and limitations

| Area | What is currently present | Limitation |
|---|---|---|
| Invoice import | Manual CSV upload | No automatic invoice intake from WhatsApp or accounting software |
| Invoice checks | Selected invoice fields and data checks | Does not certify LHDN/MyInvois compliance or guarantee acceptance |
| Receipt intake | Manual image upload in the web app | No WhatsApp Business connection |
| Receipt extraction | Gemini Vision extraction of visible receipt details | Extraction can be incomplete or incorrect |
| Duplicate checks | SHA-256 image-hash check and transaction-reference check | Does not detect every reused receipt, edited image, or fraudulent payment |
| Invoice matching | Compares receipt amount against unpaid invoice totals | Matching is primarily amount-based; invoice identity and edge cases need improvement |
| Payment status | A unique qualifying match can update an invoice to `PAID` | Not equivalent to bank-confirmed settlement |
| Human review | `NEEDS_REVIEW` status and a review endpoint/UI path are present | Review behavior and reliability still need further testing |
| Multi-company access | Not implemented as a complete SME account system | Not ready for use by multiple independent businesses |

## Current demo workflow

```mermaid
flowchart TD
    A[Upload invoice CSV] --> B[Validate selected fields]
    B --> C[Save valid invoice rows]
    D[Manually upload receipt image] --> E[Extract visible receipt details]
    E --> F[Check duplicate indicators]
    F --> G[Compare amount with unpaid invoices]
    G --> H{One qualifying amount match?}
    H -->|Yes| I[Mark invoice PAID]
    H -->|No / uncertain| J[Set NEEDS_REVIEW]
```
**Key Metrics (Sample Run)**
- Tested against 50+ edge-case invoice rows & receipt scenarios in UAT_TEST_REPORT.md.
- 100% catch rate on duplicate image uploads (SHA-256) and reused transaction references.
- Zero silent data corruption: malformed CSV rows isolate cleanly into quarantine without blocking valid rows
This diagram describes the current prototype flow, not a complete production workflow.

## Screenshots

### 1. Invoice CSV checks

![CSV Validation](images/01_csv_quarantine.png)

### 2. Receipt matched

![Receipt Auto Matched](images/02_receipt_auto_matched.png)

### 3. Receipt needs review

![Receipt Needs Review](images/03_receipt_needs_review.png)

See [UAT_TEST_REPORT.md](UAT_TEST_REPORT.md) for documented test scenarios. The report describes the tests that were run; it should not be interpreted as proof of production readiness.

## Planned improvements

These are future development goals, not features that should be assumed to work today.

| Priority | Improvement | Intended result |
|---|---|---|
| 1 | Improve reconciliation correctness | Safer invoice updates and more reliable duplicate handling |
| 2 | Improve receipt-to-invoice matching | Use invoice identity and multiple receipt fields, not amount alone |
| 3 | Strengthen review handling | Make uncertain cases easier to inspect and resolve |
| 4 | Add WhatsApp Business intake | Receive supported receipts through WhatsApp |
| 5 | Prepare for a controlled SME pilot | Add authentication, company-level data separation, secure file handling, backups and operational checks |

## Technology

- **Backend:** Python, FastAPI
- **Frontend:** React, TypeScript, Vite
- **Database:** Supabase / PostgreSQL, with an in-memory development fallback
- **Receipt extraction:** Google Gemini Vision
- **Testing and automation:** Pytest, GitHub Actions

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/hellena278/resitSync.MY.git
cd resitSync.MY
```

### 2. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp backend/.env.example backend/.env
```

Add the required values to `backend/.env`, including the Gemini API key and Supabase settings if you are using Supabase.

### 4. Start the backend

```bash
uvicorn backend.main:app --reload --port 8000
```

### 5. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

## Testing

Run the backend test suite with:

```bash
APP_ENV=development python -m pytest -v
```

GitHub Actions runs the repository's configured CI workflow on pushes. Refer to the workflow and the test report for the exact checks currently included.

## Project structure

- `backend/` — FastAPI application, invoice validation, receipt extraction, reconciliation and database schema.
- `frontend/` — React and TypeScript interface for invoice CSV upload and receipt review.
- `.github/workflows/` — GitHub Actions CI workflow.
- `images/` — Screenshots used in this README.
- `UAT_TEST_REPORT.md` — Documented testing and quality-check report.

## Scope

ResitSync.MY is a prototype focused on invoice CSV checks and receipt-to-invoice matching. It is not a full accounting package, ERP, inventory system, payroll platform, tax-filing product, or financial analytics dashboard. Live LHDN/MyInvois submission, direct bank verification, and WhatsApp Business integration are not implemented.

## License

MIT License — see [LICENSE](LICENSE).
