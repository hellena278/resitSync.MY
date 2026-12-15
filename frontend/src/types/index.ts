// Shared TypeScript Interfaces matching Backend API Models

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

export interface CSVValidationResponse {
  message: string;
  readiness_score: number;
  total_rows: number;
  valid_count: number;
  error_count: number;
  validation_report: {
    readiness_score: number;
    total_rows: number;
    valid_count: number;
    error_count: number;
    rows: CSVRowReport[];
  };
}

export interface InvoiceRecord {
  id: string;
  invoice_no: string;
  buyer_name: string;
  tin: string;
  brn_nric: string;
  address: string;
  state: string;
  phone: string;
  msic_code: string;
  subtotal: number;
  sst_rate: number;
  sst_amount: number;
  total_amount: number;
  status: "UNPAID" | "PAID" | "CANCELLED";
  created_at?: string;
}

export interface ReceiptExtractedData {
  transaction_ref_no: string | null;
  amount: number | string | null;
  date: string | null;
  bank_name: string | null;
  sender_name: string | null;
  confidence: number;
}

export interface ReceiptRecord {
  id: string;
  file_hash: string;
  image_url?: string | null;
  transaction_ref_no: string | null;
  amount: number | null;
  date: string | null;
  bank_name: string | null;
  sender_name: string | null;
  confidence: number;
  extraction_status: "HIGH_CONFIDENCE" | "LOW_CONFIDENCE";
  match_status: "AUTO_MATCHED" | "NEEDS_REVIEW" | "UNMATCHED" | "REJECTED_DUPLICATE";
  matched_invoice_id: string | null;
  created_at?: string;
}

export interface ReconcileReceiptResponse {
  file_hash: string;
  image_url?: string | null;
  match_status: "AUTO_MATCHED" | "NEEDS_REVIEW";
  extraction_status: "HIGH_CONFIDENCE" | "LOW_CONFIDENCE";
  extracted_data: ReceiptExtractedData;
  matched_invoice: InvoiceRecord | null;
  message: string;
}

export interface DashboardSummaryResponse {
  total_invoices: number;
  paid_invoices: number;
  unpaid_invoices: number;
  total_receipts: number;
  auto_matched_receipts: number;
  needs_review_receipts: number;
  invoices_list: InvoiceRecord[];
  receipts_list: ReceiptRecord[];
}
