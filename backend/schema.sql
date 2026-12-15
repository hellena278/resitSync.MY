CREATE TABLE IF NOT EXISTS invoices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    invoice_no TEXT NOT NULL UNIQUE,
    buyer_name TEXT NOT NULL,
    tin TEXT NOT NULL,
    brn_nric TEXT NOT NULL,
    address TEXT NOT NULL,
    state TEXT NOT NULL,
    phone TEXT NOT NULL,
    msic_code TEXT NOT NULL,
    subtotal NUMERIC(12, 2) NOT NULL,
    sst_rate NUMERIC(5, 2) NOT NULL,
    sst_amount NUMERIC(12, 2) NOT NULL,
    total_amount NUMERIC(12, 2) NOT NULL,
    status TEXT NOT NULL DEFAULT 'UNPAID' CHECK (status IN ('UNPAID', 'PAID', 'CANCELLED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS receipts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_hash TEXT NOT NULL UNIQUE,
    image_url TEXT,
    transaction_ref_no TEXT UNIQUE,
    amount NUMERIC(12, 2),
    date DATE,
    bank_name TEXT,
    sender_name TEXT,
    confidence NUMERIC(4, 3) NOT NULL DEFAULT 0.0,
    extraction_status TEXT NOT NULL,
    match_status TEXT NOT NULL,
    matched_invoice_id UUID REFERENCES invoices(id),
    raw_response TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    receipt_id UUID REFERENCES receipts(id),
    invoice_id UUID REFERENCES invoices(id),
    action TEXT NOT NULL,
    details TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
