import React, { useEffect, useState } from "react";
import {
  type CSVRowReport,
  MyInvoisCsvTab,
  type ValidationSummaryReport,
} from "./components/MyInvoisCsvTab";
import { ReceiptReviewTab } from "./components/ReceiptReviewTab";

const API_BASE_URL = "http://127.0.0.1:8000";

export interface InvoiceRecord {
  id: string;
  invoice_no: string;
  buyer_name: string;
  total_amount: number;
  status: "UNPAID" | "PAID" | "CANCELLED";
}

export interface ReceiptRecord {
  id: string;
  file_hash: string;
  image_url?: string | null;
  transaction_ref_no?: string | null;
  amount?: number | null;
  date?: string | null;
  bank_name?: string | null;
  sender_name?: string | null;
  confidence: number;
  extraction_status?: string;
  match_status: string;
  matched_invoice_id?: string | null;
}

const EMPTY_CSV_REPORT: ValidationSummaryReport = {
  total_rows: 0,
  valid_count: 0,
  error_count: 0,
  readiness_score: 0.0,
  rows: [],
};

export default function App() {
  const [activeTab, setActiveTab] = useState<"csv" | "receipts">("csv");
  const [csvReport, setCsvReport] =
    useState<ValidationSummaryReport>(EMPTY_CSV_REPORT);
  const [receipts, setReceipts] = useState<ReceiptRecord[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
  const [statusBanner, setStatusBanner] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  // Load saved invoices and receipts from Supabase on page load/refresh
  const fetchSavedWorkspace = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/dashboard/summary`);
      if (!res.ok) return;
      const data = await res.json();

      if (data.invoices_list) {
        setInvoices(data.invoices_list);

        setCsvReport({
          total_rows: data.invoices_list.length,
          valid_count: data.invoices_list.length,
          error_count: 0,
          readiness_score: data.invoices_list.length > 0 ? 100.0 : 0.0,
          rows: data.invoices_list.map((inv: any, idx: number) => ({
            row_number: idx + 1,
            is_valid: true,
            normalized_fields: {
              ...inv,
              invoice_no: inv.invoice_no,
              invoice_number: inv.invoice_no,
            },
            errors: [],
          })),
        });
      }

      if (data.receipts_list) {
        setReceipts(data.receipts_list);
      }
    } catch {
      // Ignore if backend is offline
    }
  };

  useEffect(() => {
    fetchSavedWorkspace();
  }, []);

  const handleDownloadSampleCsv = () => {
    const csvContent = [
      "invoice_no,buyer_name,tin,brn_nric,address,state,phone,msic_code,subtotal,sst_rate,sst_amount,total_amount",
      "INV-2026-301,Paka Offshore Marine Sdn Bhd,C28910451020,202101004512,Lot 14 Kawasan Perindustrian Paka,Terengganu,0199823411,62010,1500.00,8,120.00,1620.00",
      "INV-2026-302,Kerteh Energy Logistics Sdn Bhd,C31029384756,202001008812,No 45 Jalan Kemaman Kerteh,Terengganu,0199112233,52299,2500.00,8,200.00,2700.00",
      "INV-2026-303,Nurul Aina Binti Zulkifli,IG20491827364,920415-11-5218,No 8 Taman Cempaka Dungun,Terengganu,+60139112233,47111,450.00,8,36.00,486.00",
      "INV-2026-304,Desa Tani Agrotech Enterprise,C19283746500,201903028811,Jalan Gong Badak Kuala Nerus,Terengganu,0123456789,01111,2000.00,0,0.00,2000.00",
      "INV-2026-308,Syarikat Maju Terus,BAD_TIN_888,202001009911,No 22 Jalan Sultan Ismail,Kuala Lumpur,0178889999,62010,500.00,8,40.00,540.00",
      "INV-2026-309,Klinik Keluarga Mesra,C30192837465,201801003344,,Selangor,0162223333,86201,300.00,8,10.00,324.00",
    ].join("\n");

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "resitsync_sample_invoices.csv";
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsLoading(true);
    setStatusBanner(null);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE_URL}/api/invoices/upload-csv`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "CSV upload failed");

      // Keep the full validation report (including the 3 quarantined errors) visible
      setCsvReport(data.validation_report);
      setStatusBanner(
        `Uploaded ${file.name}: ${data.valid_count} valid saved to Supabase, ${data.error_count} flagged.`
      );

      // Update invoices dropdown list without overwriting csvReport
      const summaryRes = await fetch(`${API_BASE_URL}/api/dashboard/summary`);
      if (summaryRes.ok) {
        const summary = await summaryRes.json();
        if (summary.invoices_list) {
          setInvoices(summary.invoices_list);
        }
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "CSV upload failed";
      setStatusBanner(`Error: ${msg}`);
    } finally {
      setIsLoading(false);
      e.target.value = "";
    }
  };

  const handleReceiptUpload = async (
    e: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsLoading(true);
    setStatusBanner(null);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE_URL}/api/receipts/reconcile`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Receipt rejected");

      setStatusBanner(`Receipt Result: ${data.match_status} — ${data.message}`);
      setActiveTab("receipts");

      const summaryRes = await fetch(`${API_BASE_URL}/api/dashboard/summary`);
      if (summaryRes.ok) {
        const summary = await summaryRes.json();
        setReceipts(summary.receipts_list || []);
        setInvoices(summary.invoices_list || []);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Receipt rejected";
      setStatusBanner(`Blocked / Alert: ${msg}`);
    } finally {
      setIsLoading(false);
      e.target.value = "";
    }
  };

  const handleRevalidateRow = (updatedRows: CSVRowReport[]) => {
    setCsvReport((prev) => ({
      ...prev,
      rows: updatedRows,
    }));
    setStatusBanner("Row updated locally. Re-upload CSV to commit to Supabase.");
  };

  const handleApproveMatch = async (
    receiptId: string,
    invoiceId: string,
    updatedRef?: string,
    updatedAmount?: number
  ) => {
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/receipts/${receiptId}/review`,
        {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "APPROVE",
            matched_invoice_id: invoiceId || null,
            transaction_ref_no: updatedRef || null,
            amount: updatedAmount ?? null,
          }),
        }
      );
      if (res.ok) {
        setStatusBanner("Receipt approved and invoice marked PAID in Supabase!");
        setReceipts((prev) =>
          prev.map((r) =>
            r.id === receiptId ? { ...r, match_status: "AUTO_MATCHED" } : r
          )
        );
        await fetchSavedWorkspace();
      }
    } catch {
      setStatusBanner("Failed to connect to backend.");
    }
  };

  // Clears ONLY the frontend screen while keeping all valid data safe in Supabase
  const handleClearScreen = () => {
    setCsvReport(EMPTY_CSV_REPORT);
    setReceipts([]);
    setStatusBanner(
      "Frontend screen cleared to 0 (all valid records remain saved in Supabase)."
    );
  };

  const unpaidInvoices = invoices.filter((inv) => inv.status === "UNPAID");

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900">
              ResitSync MY
            </h1>
            <p className="text-xs text-slate-500">
              LHDN MyInvois Pre-Flight Validator & WhatsApp Receipt Reconciler
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={handleDownloadSampleCsv}
              className="rounded-lg border border-slate-200 bg-slate-100 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-200"
            >
              ↓ Sample CSV
            </button>

            <label className="cursor-pointer rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-xs hover:bg-slate-50">
              {isLoading ? "Processing..." : "+ Upload Invoice CSV"}
              <input
                type="file"
                accept=".csv"
                onChange={handleCsvUpload}
                disabled={isLoading}
                className="hidden"
              />
            </label>

            <label className="cursor-pointer rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white shadow-xs hover:bg-slate-800">
              {isLoading ? "Scanning..." : "+ Upload Bank Receipt"}
              <input
                type="file"
                accept="image/*"
                onChange={handleReceiptUpload}
                disabled={isLoading}
                className="hidden"
              />
            </label>

                        <button
              type="button"
              onClick={handleClearScreen}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              Clear Screen
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-6">
        {statusBanner && (
          <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-medium text-slate-800 shadow-xs">
            <span>{statusBanner}</span>
            <button
              onClick={() => setStatusBanner(null)}
              className="text-xs text-slate-400 hover:text-slate-700"
            >
              Dismiss ✕
            </button>
          </div>
        )}

        <div className="flex gap-2 border-b border-slate-200 pb-3">
          <button
            onClick={() => setActiveTab("csv")}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
              activeTab === "csv"
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-600 hover:bg-slate-100"
            }`}
          >
            1. LHDN MyInvois CSV Validator
          </button>

          <button
            onClick={() => setActiveTab("receipts")}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
              activeTab === "receipts"
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-600 hover:bg-slate-100"
            }`}
          >
            2. Receipt Review Queue (
            {receipts.filter((r) => r.match_status === "NEEDS_REVIEW").length})
          </button>
        </div>

        {activeTab === "csv" ? (
          <MyInvoisCsvTab
            report={csvReport}
            onRevalidateRow={handleRevalidateRow}
          />
        ) : (
          <ReceiptReviewTab
            receipts={receipts}
            unpaidInvoices={unpaidInvoices}
            onApproveMatch={handleApproveMatch}
          />
        )}
      </main>
    </div>
  );
}
