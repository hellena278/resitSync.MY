import React, { useState } from "react";

export interface ValidationError {
  column: string;
  message: string;
  fix_hint: string;
}

export interface CSVRowReport {
  row_number: number;
  invoice_no: string;
  is_valid: boolean;
  errors: ValidationError[];
  normalized_fields: Record<string, string | number | null>;
}

export interface ValidationSummaryReport {
  readiness_score: number;
  total_rows: number;
  valid_count: number;
  error_count: number;
  rows: CSVRowReport[];
}

interface Props {
  report: ValidationSummaryReport;
  onRevalidateRow: (updatedRows: CSVRowReport[]) => void;
}

export const MyInvoisCsvTab: React.FC<Props> = ({
  report,
  onRevalidateRow,
}) => {
  const [filter, setFilter] = useState<"ALL" | "ERRORS" | "VALID">("ALL");
  const [editingRowNum, setEditingRowNum] = useState<number | null>(null);
  const [draftFields, setDraftFields] = useState<
    Record<string, string | number | null>
  >({});

  const filteredRows = report.rows.filter((row) => {
    if (filter === "ERRORS") return !row.is_valid;
    if (filter === "VALID") return row.is_valid;
    return true;
  });

  const startEditing = (row: CSVRowReport) => {
    setEditingRowNum(row.row_number);
    setDraftFields({ ...row.normalized_fields });
  };

  const handleSaveRow = (rowNumber: number) => {
    const updatedRows = report.rows.map((row) =>
      row.row_number === rowNumber
        ? { ...row, normalized_fields: { ...draftFields } }
        : row
    );
    setEditingRowNum(null);
    onRevalidateRow(updatedRows);
  };

  return (
    <div className="space-y-6">
      {/* Top Readiness Banner */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <p className="text-xs font-medium uppercase text-slate-500">
            LHDN Readiness Score
          </p>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {report.readiness_score.toFixed(1)}%
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <p className="text-xs font-medium uppercase text-slate-500">
            Total Rows
          </p>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {report.total_rows}
          </p>
        </div>

        <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
          <p className="text-xs font-medium uppercase text-emerald-700">
            Passed (Saved to DB)
          </p>
          <p className="mt-1 text-2xl font-bold text-emerald-700">
            {report.valid_count}
          </p>
        </div>

        <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-4">
          <p className="text-xs font-medium uppercase text-rose-700">
            Quarantined Errors
          </p>
          <p className="mt-1 text-2xl font-bold text-rose-700">
            {report.error_count}
          </p>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            LHDN MyInvois Pre-Flight Diagnostic Report
          </h2>
          <p className="text-sm text-slate-500">
            Fix flagged TIN, MSIC, address, or 8% SST errors inline and
            re-validate.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1 text-xs font-medium">
          {(["ALL", "ERRORS", "VALID"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setFilter(tab)}
              className={`rounded-md px-3 py-1.5 transition ${
                filter === tab
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {tab === "ALL"
                ? `All (${report.total_rows})`
                : tab === "ERRORS"
                ? `Errors (${report.error_count})`
                : `Valid (${report.valid_count})`}
            </button>
          ))}
        </div>
      </div>

      {/* Rows Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3">Row / Invoice</th>
              <th className="px-4 py-3">Buyer & TIN</th>
              <th className="px-4 py-3">MSIC / Total</th>
              <th className="px-4 py-3">Status & Diagnostics</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filteredRows.map((row) => {
              const isEditing = editingRowNum === row.row_number;
              const nf = row.normalized_fields;

              return (
                <tr key={row.row_number} className="align-top hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-900">
                    <span className="text-xs text-slate-400">
                      #{row.row_number}
                    </span>
                    <div>{row.invoice_no || "MISSING_INV"}</div>
                  </td>

                  <td className="px-4 py-3">
                    {isEditing ? (
                      <div className="space-y-2">
                        <input
                          type="text"
                          value={String(draftFields.tin ?? "")}
                          onChange={(e) =>
                            setDraftFields({
                              ...draftFields,
                              tin: e.target.value,
                            })
                          }
                          placeholder="TIN (e.g. C25849102030)"
                          className="w-full rounded border border-slate-300 px-2 py-1 font-mono text-xs"
                        />
                        <input
                          type="text"
                          value={String(draftFields.address ?? "")}
                          onChange={(e) =>
                            setDraftFields({
                              ...draftFields,
                              address: e.target.value,
                            })
                          }
                          placeholder="Buyer Address"
                          className="w-full rounded border border-slate-300 px-2 py-1 text-xs"
                        />
                      </div>
                    ) : (
                      <>
                        <div className="font-medium text-slate-800">
                          {nf.buyer_name || "—"}
                        </div>
                        <div className="font-mono text-xs text-slate-500">
                          TIN: {nf.tin || "MISSING"}
                        </div>
                      </>
                    )}
                  </td>

                  <td className="px-4 py-3">
                    {isEditing ? (
                      <div className="space-y-2">
                        <input
                          type="text"
                          value={String(draftFields.msic_code ?? "")}
                          onChange={(e) =>
                            setDraftFields({
                              ...draftFields,
                              msic_code: e.target.value,
                            })
                          }
                          placeholder="MSIC (5 digits)"
                          className="w-full rounded border border-slate-300 px-2 py-1 font-mono text-xs"
                        />
                        <input
                          type="number"
                          step="0.01"
                          value={String(draftFields.sst_amount ?? "")}
                          onChange={(e) =>
                            setDraftFields({
                              ...draftFields,
                              sst_amount: e.target.value,
                            })
                          }
                          placeholder="SST Amount"
                          className="w-full rounded border border-slate-300 px-2 py-1 text-xs"
                        />
                      </div>
                    ) : (
                      <>
                        <div className="font-mono text-xs text-slate-600">
                          MSIC: {nf.msic_code || "—"}
                        </div>
                        <div className="font-semibold text-slate-900">
                          RM {Number(nf.total_amount || 0).toFixed(2)}
                        </div>
                      </>
                    )}
                  </td>

                  <td className="px-4 py-3">
                    {row.is_valid ? (
                      <span className="inline-flex items-center rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
                        LHDN Ready
                      </span>
                    ) : (
                      <div className="space-y-1.5">
                        <span className="inline-flex items-center rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-medium text-rose-800">
                          {row.errors.length} Error(s)
                        </span>
                        {row.errors.map((err, idx) => (
                          <div
                            key={idx}
                            className="rounded-md bg-rose-50 p-2 text-xs text-rose-800"
                          >
                            <span className="font-semibold">
                              [{err.column}]
                            </span>{" "}
                            {err.message}
                            <div className="mt-1 text-[11px] text-rose-600">
                              Fix: {err.fix_hint}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </td>

                  <td className="px-4 py-3 text-right">
                    {!row.is_valid &&
                      (isEditing ? (
                        <div className="inline-flex gap-2">
                          <button
                            onClick={() => handleSaveRow(row.row_number)}
                            className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-emerald-700"
                          >
                            Save
                          </button>
                          <button
                            onClick={() => setEditingRowNum(null)}
                            className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => startEditing(row)}
                          className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
                        >
                          Fix Row
                        </button>
                      ))}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

