import React, { useState } from "react";

interface ReceiptRecord {
  id: string;
  match_status: string;
  bank_name?: string | null;
  sender_name?: string | null;
  transaction_ref_no?: string | null;
  amount?: number | null;
  confidence: number;
  matched_invoice_id?: string | null;
  image_url?: string | null;
  file_hash: string;
}

interface InvoiceRecord {
  id: string;
  invoice_no: string;
  buyer_name: string;
  total_amount: number;
}

interface Props {
  receipts: ReceiptRecord[];
  unpaidInvoices?: InvoiceRecord[];
  onApproveMatch: (
    receiptId: string,
    invoiceId: string,
    updatedRef?: string,
    updatedAmount?: number
  ) => void;
  onRejectReceipt?: (receiptId: string) => void;
}

export const ReceiptReviewTab: React.FC<Props> = ({
  receipts,
  unpaidInvoices = [],
  onApproveMatch,
  onRejectReceipt,
}) => {
  const [selectedReceipt, setSelectedReceipt] = useState<ReceiptRecord | null>(
    null
  );
  const [selectedInvoiceId, setSelectedInvoiceId] = useState<string>("");
  const [editedRef, setEditedRef] = useState<string>("");
  const [editedAmount, setEditedAmount] = useState<string>("");

  const reviewQueue = receipts.filter((r) => r.match_status === "NEEDS_REVIEW");

  const openDrawer = (receipt: ReceiptRecord) => {
    setSelectedReceipt(receipt);
    setEditedRef(receipt.transaction_ref_no || "");
    setEditedAmount(receipt.amount !== null ? String(receipt.amount) : "");
    setSelectedInvoiceId(receipt.matched_invoice_id || "");
  };

  const handleConfirm = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedReceipt) return;
    onApproveMatch(
      selectedReceipt.id,
      selectedInvoiceId,
      editedRef || undefined,
      editedAmount ? parseFloat(editedAmount) : undefined
    );
    setSelectedReceipt(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Receipt Review Queue ({reviewQueue.length})
          </h2>
          <p className="text-sm text-slate-500">
            Verify low-confidence or ambiguous bank screenshots before settling
            invoices.
          </p>
        </div>
      </div>

      {reviewQueue.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          All clear! No receipts currently waiting for manual review.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">Bank / Sender</th>
                <th className="px-4 py-3">Ref No</th>
                <th className="px-4 py-3">Amount (MYR)</th>
                <th className="px-4 py-3">AI Confidence</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {reviewQueue.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {r.bank_name || "Unknown Bank"}
                    <div className="text-xs font-normal text-slate-500">
                      {r.sender_name || "Unidentified Sender"}
                    </div>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-700">
                    {r.transaction_ref_no || "MISSING"}
                  </td>
                  <td className="px-4 py-3 font-semibold text-slate-900">
                    {r.amount !== null ? `RM ${Number(r.amount).toFixed(2)}` : "—"}
                  </td>
                  <td className="px-4 py-3">
                    <span className="inline-flex items-center rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                      {Math.round(Number(r.confidence) * 100)}%
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => openDrawer(r)}
                      className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
                    >
                      Inspect & Match
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Side-by-Side Verification Drawer */}
      {selectedReceipt && (
        <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs">
          <div className="flex h-full w-full max-w-3xl flex-col bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
              <h3 className="text-base font-semibold text-slate-900">
                Side-by-Side Receipt Verification
              </h3>
              <button
                onClick={() => setSelectedReceipt(null)}
                className="text-sm text-slate-500 hover:text-slate-800"
              >
                Close ✕
              </button>
            </div>

            <div className="grid flex-1 grid-cols-1 gap-6 overflow-y-auto p-6 md:grid-cols-2">
              {/* Left Pane: Uploaded Receipt Screenshot */}
              <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50 p-4">
                {selectedReceipt.image_url ? (
                  <img
                    src={selectedReceipt.image_url}
                    alt="Uploaded Bank Receipt"
                    className="max-h-96 rounded-lg object-contain shadow-xs"
                  />
                ) : (
                  <div className="text-center text-xs text-slate-400">
                    No image preview stored for this receipt.
                    <div className="mt-1 font-mono text-[10px]">
                      SHA-256: {selectedReceipt.file_hash.slice(0, 16)}...
                    </div>
                  </div>
                )}
              </div>

              {/* Right Pane: Editable Fields & Invoice Selector */}
              <form onSubmit={handleConfirm} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700">
                    Transaction Reference No
                  </label>
                  <input
                    type="text"
                    value={editedRef}
                    onChange={(e) => setEditedRef(e.target.value)}
                    placeholder="e.g. MBB2026121401"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-700">
                    Transfer Amount (MYR)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={editedAmount}
                    onChange={(e) => setEditedAmount(e.target.value)}
                    placeholder="250.00"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-700">
                    Link to Unpaid Invoice
                  </label>
                  <select
                    value={selectedInvoiceId}
                    onChange={(e) => setSelectedInvoiceId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="">-- Select Unpaid Invoice --</option>
                    {unpaidInvoices.map((inv) => (
                      <option key={inv.id} value={inv.id}>
                        {inv.invoice_no} — {inv.buyer_name} (RM{" "}
                        {Number(inv.total_amount).toFixed(2)})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex gap-3 pt-4">
                  <button
                    type="submit"
                    className="flex-1 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
                  >
                    Approve & Settle
                  </button>
                  {onRejectReceipt && (
                    <button
                      type="button"
                      onClick={() => {
                        onRejectReceipt(selectedReceipt.id);
                        setSelectedReceipt(null);
                      }}
                      className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm font-medium text-rose-700 hover:bg-rose-100"
                    >
                      Reject
                    </button>
                  )}
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
