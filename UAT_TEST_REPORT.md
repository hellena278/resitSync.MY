ResitSync MY — Testing & Quality Check Summary

Before exporting ResitSync MY, I ran both automated unit tests (24/24 passing via pytest) and four end-to-end User Acceptance Tests (UAT) to make sure bad invoice data gets caught before LHDN submission, valid bank receipts settle automatically, and payment mismatches never get approved by mistake.

1. End-to-End UAT Summary


Test	What I Checked	Expected Result	Status
1. Invoice File Check
	Uploaded a 10-row invoice file (7 valid invoices + 3 with missing address, bad TIN, or wrong SST math).	Save the 7 valid invoices to the database and flag the 3 problem rows so they can be fixed before submission.	Pass
2. Exact Receipt Match
	Uploaded a clear bank receipt matching INV-2026-301 (RM 1,620.00).	Read the receipt details automatically, match the invoice, and update its status from UNPAID to PAID.	Pass
3. Mismatched Receipt
	Uploaded a receipt for INV-2026-302 showing a partial payment (RM 1,000.00 instead of RM 2,700.00).	Catch the difference, keep the invoice UNPAID, and send the receipt to the Needs Review queue for manual approval.	Pass
4. Duplicate & Page Refresh
	Uploaded the exact same receipt twice and refreshed the browser page.	Block the duplicate receipt so it isn't counted twice, and keep all saved invoices and receipts visible after refreshing.	Pass


2. Visual Proof


1. LHDN Pre-Flight CSV Validation & Quarantine


2. Automated Receipt Reconciliation (AUTO_MATCHED)


3. Partial Payment Exception Queue (NEEDS_REVIEW)


3. Issues Caught & Fixed During Testing

1. Missing Industry Codes Rejected Valid Invoices
	• Problem: Three valid invoices were flagged as errors during the first CSV upload.
	• Fix: Added the missing official LHDN MSIC industry codes (52299, 47510, 28110) to backend/data/msic_codes.json so all valid invoices pass cleanly.
2. Receipt Reader Returned Blank Results (0% Confidence)
	• Problem: Uploading a receipt initially failed silently and sent every receipt to manual review with blank details.
	• Fix: Updated extractor.py to load backend/.env explicitly (override=True), added error logging so issues show up clearly, and implemented a fallback loop (gemini-3.5-flash-lite → gemini-3.5-flash) in case one model is temporarily unavailable.
3. Screen Reset on Browser Refresh
	• Problem: Refreshing the page cleared the screen even though the records were safely saved in Supabase, and uploading a CSV hid the flagged error rows too quickly.
	• Fix: Updated App.tsx to reload saved records from /api/dashboard/summary when the page opens while keeping flagged CSV errors visible right after upload.