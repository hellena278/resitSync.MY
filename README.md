# ResitSync.MY

[![ResitSync CI](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml/badge.svg)](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml)

**A payment-receipt checking prototype for Malaysian SMEs.**

ResitSync.MY is designed to help small businesses reduce manual work when checking customer payment receipts. The intended workflow is to receive receipts through WhatsApp, extract payment details, match them against outstanding invoices, and update invoice payment status when the match is reliable.

> **Current stage:** Portfolio/demo prototype. WhatsApp integration is not implemented yet. The current demo uses manual receipt uploads and invoice CSV uploads.

---

## The problem

SMEs may receive many bank-transfer screenshots from customers through messaging apps. Staff then have to open each receipt, read the payment details, find the related invoice, and update its status manually.

ResitSync.MY aims to simplify that process:

- Read payment details from receipt images.
- Compare receipts with outstanding invoices.
- Mark a clearly matched invoice as `PAID`.
- Send uncertain, duplicate, or unmatched receipts for human review.
- Keep a record of receipt checks and payment-status changes.

## Intended workflow

```mermaid
flowchart TD
    A[Customer sends invoice or payment receipt through WhatsApp] --> B[ResitSync receives the document]
    B --> C[Extract relevant details]
    C --> D[Find and compare invoice]
    D --> E{Is the match reliable and unique?}
    E -->|Yes| F[Update invoice to PAID]
    E -->|No / uncertain| G[Send to NEEDS_REVIEW]
    F --> H[Save result and status history]
    G --> H
```

**Important:** A receipt image is evidence submitted by a customer; it does not independently prove that money has reached the SME's bank account. Uncertain cases should be checked by a person or verified against bank records.

## What works in the current demo

| Area | Current implementation | Status |
|---|---|---|
| Invoice intake | Upload invoice data using CSV | Implemented |
| Invoice validation | Checks selected buyer, TIN, MSIC, state, phone and SST fields | Implemented in demo |
| Receipt intake | Manually upload receipt images through the web app | Implemented |
| Receipt extraction | Gemini Vision extracts visible receipt details | Implemented in demo |
| Duplicate detection | SHA-256 image hash and transaction-reference checks | Implemented; consistency needs further testing |
| Invoice matching | Compares extracted receipt details with outstanding invoices; current matching is primarily amount-based | Implemented; needs improvement |
| Payment status | Supports automatic matching and manual review flows | Implemented in demo; reliability fixes required |
| WhatsApp connection | Receive receipts/documents directly from WhatsApp Business | Not implemented |
| Company accounts | Separate logins and data access for different SMEs | Not implemented |

The invoice validation feature is currently part of the prototype. The main product direction is receipt checking and invoice payment-status updates, not a full LHDN submission or accounting platform.

## Demo

The current demo uses synthetic test data and manual uploads.

### 1. Invoice CSV validation

![CSV Validation](images/01_csv_quarantine.png)

### 2. Receipt automatically matched

![Receipt Auto Matched](images/02_receipt_auto_matched.png)

### 3. Receipt sent for review

![Receipt Needs Review](images/03_receipt_needs_review.png)

See [UAT_TEST_REPORT.md](UAT_TEST_REPORT.md) for the project's documented test scenarios.

## How the current prototype works

1. **Import invoice records:** Upload an invoice CSV. The backend validates selected fields and separates valid rows from rows that need correction.
2. **Upload a receipt:** A user manually uploads a receipt image through the web interface.
3. **Check for duplicates:** The backend checks the uploaded image hash and transaction reference.
4. **Extract receipt details:** Gemini Vision reads visible information such as amount, date, bank and transaction reference.
5. **Compare with invoices:** The reconciler checks the extracted information against outstanding invoices. The current matching logic is primarily amount-based.
6. **Update or review:** A qualifying match can be marked `PAID`; uncertain or unmatched cases are sent to `NEEDS_REVIEW` for a human decision.

The current implementation is a prototype. Do not treat an automatic match as bank-confirmed settlement.

## Upgrade roadmap

The next development steps are intentionally limited to the SME receipt-checking workflow.

| Phase | Focus | Outcome |
|---|---|---|
| 1 | Fix reconciliation reliability | Prevent inconsistent payment updates, duplicate settlement and audit-record failures |
| 2 | Improve receipt-to-invoice matching | Use invoice identity and multiple available receipt fields; handle partial, overpaid and ambiguous cases safely |
| 3 | Add WhatsApp Business intake | Receive messages and supported invoice/receipt attachments |
| 4 | Complete the review and status workflow | Make PAID, UNPAID and NEEDS_REVIEW outcomes clear and traceable |
| 5 | Prepare a controlled SME pilot | Add basic authentication, company data separation, secure file handling, backups and operational checks |

### Deliberately out of scope

ResitSync.MY is not intended to become a full accounting package, ERP, inventory system, payroll platform, tax-filing product, or financial analytics dashboard. Direct bank verification and live LHDN/MyInvois submission are not part of the current prototype.

## Technology

- **Backend:** Python, FastAPI
- **Frontend:** React, TypeScript, Vite
- **Database:** Supabase / PostgreSQL, with an in-memory development adapter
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

Add the required values to `backend/.env`, including the Gemini API key and Supabase settings if using the Supabase database.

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

Follow any additional setup instructions in the repository if your local environment requires them.

## Testing

Run the backend test suite with:

```bash
APP_ENV=development python -m pytest -v
```

GitHub Actions runs the repository's CI workflow on pushes. Refer to the workflow and the test report for the current checks; test counts and documented results should be kept consistent as the suite changes.

## Current limitations

- WhatsApp Business integration is not available yet; receipts are uploaded manually in the current demo.
- Invoice records are currently imported through CSV rather than automatically ingested from WhatsApp documents.
- Receipt matching is primarily amount-based and needs stronger invoice identification and edge-case handling.
- A receipt image does not confirm that funds have cleared into the SME's bank account.
- The prototype does not yet provide complete authentication and company-level data isolation for multiple SMEs.
- The project has not been validated as a production service with live SME financial data.

## Project structure

- `backend/` — FastAPI application, invoice validation, receipt extraction, reconciliation and database schema.
- `frontend/` — React and TypeScript user interface for invoice upload and receipt review.
- `.github/workflows/` — GitHub Actions CI workflow.
- `images/` — Screenshots used in this README.
- `UAT_TEST_REPORT.md` — Documented testing and quality-check report.

## License

MIT License — see [LICENSE](LICENSE).
