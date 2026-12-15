# ResitSync.MY
[![ResitSync CI](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml/badge.svg)](https://github.com/hellena278/resitSync.MY/actions/workflows/ci.yml)


**Stop LHDN e-Invoice rejections and eliminate manual WhatsApp bank receipt checking for Malaysian SMEs.**

## Why? -> Solved Problem & Saved Time
Malaysian businesses lose hours every week fixing rejected LHDN e-Invoices and manually matching customer WhatsApp bank transfer screenshots against unpaid bills. **ResitSync.MY** catches invoice mistakes *before* tax submission and uses AI to read bank receipts, match payments automatically, and flag anything suspicious for human review.

### Before vs. After ResitSync.MY

| Daily Task | Before (Manual Work) | After (With ResitSync.MY) | Time & Effort Saved |
| :--- | :--- | :--- | :--- |
| **Checking LHDN Invoices** | Staff manually check customer Tax IDs (TIN), industry codes (MSIC), addresses, and SST tax math row by row—or only spot mistakes *after* LHDN rejects the file. | Automatically checks every row in **under 1 second**, saves clean invoices to the database (`UNPAID`), and highlights broken rows with clear instructions on how to fix them. | Eliminates manual spreadsheet checking and prevents LHDN rejection delays. |
| **Matching Bank Receipts** | Staff open WhatsApp payment screenshots one by one, type the reference number and amount, and hunt for the matching invoice manually. | AI reads the bank name, reference number, date, and RM amount from the screenshot and marks exact matches as **`PAID`** automatically. | Cuts receipt checking from **3–5 minutes per receipt** down to **a few seconds**. |
| **Catching Short Payments** | Partial payments or wrong transfer amounts easily slip through unnoticed or require manual calculator checks. | Any receipt with a mismatched amount or blurry text is held in a **Needs Review** queue while keeping the invoice `UNPAID` until a manager approves. | Prevents accidental approvals on short payments without manual math checks. |
| **Blocking Duplicate Receipts** | Staff accidentally record the same forwarded WhatsApp screenshot twice, inflating sales numbers. | Automatically recognizes duplicate receipt files and reference numbers and blocks them immediately. | Eliminates end-of-month accounting cleanup caused by double entries. |

## Demo
**Sample Test Run (`10-row invoice file` + `bank receipt screenshots`) -> Result:**
* **Invoice Pre-Check:** `7` valid invoices saved as `UNPAID`; `3` broken rows caught and quarantined with exact fix hints (`70%` readiness score).
* **Exact Receipt (`INV-2026-301`, `RM 1,620.00`):** Read at `99%` AI confidence and settled automatically (`AUTO_MATCHED` -> `PAID`).
* **Short Payment (`INV-2026-302`, `RM 1,000.00` vs `RM 2,700.00`):** Held in the **Needs Review** queue; uploading the same receipt twice is blocked automatically.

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
    F -->|Uploaded Before| I[Duplicate Blocked]
```

1. **Checks Invoice Files Early:** Scans uploaded CSV files to ensure customer Tax IDs, 5-digit industry codes, addresses, and SST tax calculations follow LHDN rules.
2. **Separates Clean vs. Broken Rows:** Saves valid invoices safely into the database without duplicating existing records, while listing broken rows with plain-English fix tips.
3. **Blocks Duplicate Receipts:** Checks every uploaded image's unique digital fingerprint and bank reference number so the same receipt can never be counted twice.
4. **Reads Receipt Screenshots with AI:** Uses Google Gemini Vision (with an automatic backup model if one server is busy) to read the bank name, reference ID, date, and RM amount.
5. **Auto-Settles or Flags for Review:** Marks an invoice `PAID` only when the AI is `>= 85%` confident and the RM amount matches exactly; sends partial payments or unclear images to a human review queue.

## Quick start

```bash
# 1. Download the project and install Python packages
git clone https://github.com/hellena278/resitSync.MY.git
cd resitSync.MY
pip install -r requirements.txt

# 2. Add your API keys inside backend/.env
# GEMINI_API_KEY=your_key
# SUPABASE_URL=your_url
# SUPABASE_KEY=your_key

# 3. Start the backend server (port 8000)
uvicorn backend.main:app --reload --port 8000

# 4. Start the web dashboard (port 5173) in a second terminal
cd frontend && npm install && npm run dev
```

## Validation rules

| Rule | What It Checks | Plain-English Rule | What Happens If It Fails |
| :--- | :--- | :--- | :--- |
| **Rule A** | Customer Tax ID (TIN) | Must follow valid LHDN Individual (`IG...`), Company (`C...`), or General Public (`EI...`) formats. | Row held in error list |
| **Rule B** | Industry Code (MSIC) | Must be a real 5-digit code listed in LHDN's official business activity table. | Row held in error list |
| **Rule C** | Required Buyer Details | Buyer name, registration/IC number, address, state, and phone cannot be blank. | Row held in error list |
| **Rule D** | SST Tax Math | `Subtotal + SST` must equal `Total Amount`, and SST must match the stated tax rate (`8%` or `0%`). | Row held in error list |
| **Rule E** | No Duplicate Invoices | Prevents the same invoice number from appearing twice in one upload file. | Row held in error list |
| **Rule F** | State & Phone Format | State must be a valid Malaysian state/territory, and phone must follow `01...` or `+60...` format. | Row held in error list |
| **Gate G** | Receipt Safety Check | Blocks duplicate uploads and requires `>= 85%` AI confidence plus an exact RM amount match. | Duplicate blocked or sent to **Needs Review** |

## Project structure

| Path | Description |
| :--- | :--- |
| `.github/workflows/` | Automated GitHub testing workflow that runs 24 quality checks on every update |
| `backend/` | Python server, LHDN rule checker, AI receipt reader, payment matcher, and MSIC code table |
| `frontend/` | Web dashboard for uploading CSV files, fixing errors, and approving flagged receipts |
| `images/` | Screenshots showing the invoice error checker, auto-matched receipts, and review queue |
| `README.md` | Project overview, before/after comparison, rules, and setup instructions |
| `UAT_TEST_REPORT.md` | Real-world testing summary and log of issues caught and fixed |
| `requirements.txt` | List of Python packages needed to run the app and automated tests |

## Testing
* **Automated Quality Checks:** Runs **24 automated tests** via GitHub Actions every time code is updated to ensure tax math, duplicate blocking, and API routes never break.

```bash
# Run all 24 automated tests locally
python -m pytest -v
```

## Limitations and roadmap
* **Staff Logins & Permissions:** Currently built as a single-user demo workspace; next step is adding staff login accounts (Clerk vs. Finance Manager approval roles).
* **Multi-Invoice Payments:** Currently matches 1 receipt to 1 invoice; planned upgrade to handle a single lump-sum transfer paying multiple invoices at once.
* **Direct WhatsApp & LHDN Sync:** Planned integration to receive customer receipts straight from WhatsApp and submit approved invoices directly to LHDN MyInvois.

## License
MIT License
