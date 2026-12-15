import os
from pathlib import Path
import pytest

from backend.app.validator import (
    load_msic_codes,
    validate_invoice_csv,
    validate_mandatory_fields,
    validate_msic,
    validate_sst_math,
    validate_tin,
)

# Resolve paths relative to the backend/ directory
BACKEND_DIR = Path(__file__).resolve().parent.parent
MSIC_TEST_JSON = str(BACKEND_DIR / "data" / "msic_codes.json")
DIRTY_TEST_CSV = str(BACKEND_DIR / "data" / "dirty_invoices.csv")


@pytest.fixture
def msic_set():
    return load_msic_codes(MSIC_TEST_JSON)


# --- Rule A: TIN Format Tests ---
def test_valid_company_tin():
    valid, msg = validate_tin("C25849102030")
    assert valid is True
    assert msg == ""


def test_valid_individual_tin():
    valid, msg = validate_tin("IG12345678901")
    assert valid is True


def test_valid_general_public_tin():
    valid, msg = validate_tin("EI00000000010")
    assert valid is True


def test_invalid_tin_prefix():
    valid, msg = validate_tin("INVALID_TIN_999")
    assert valid is False
    assert "Invalid LHDN TIN format" in msg


# --- Rule B: MSIC Lookup Tests ---
def test_valid_msic(msic_set):
    valid, msg = validate_msic("62010", msic_set)
    assert valid is True


def test_leading_zero_msic(msic_set):
    valid, msg = validate_msic("01111", msic_set)
    assert valid is True


def test_invalid_msic_code(msic_set):
    valid, msg = validate_msic("99999", msic_set)
    assert valid is False
    assert "not present in official LHDN lookup table" in msg


# --- Rule C: Mandatory Buyer Fields Tests ---
def test_missing_address_phone():
    row = {
        "buyer_name": "Incomplete Enterprise",
        "brn_nric": "201803011223",
        "address": "",
        "state": "Kuala Lumpur",
        "phone": None,
    }
    errors = validate_mandatory_fields(row)
    assert len(errors) == 2
    cols = [e["column"] for e in errors]
    assert "address" in cols
    assert "phone" in cols


# --- Rule D: SST Math Tests ---
def test_valid_sst_8_percent():
    errors = validate_sst_math("1000.00", "8", "80.00", "1080.00")
    assert len(errors) == 0


def test_sst_math_mismatch():
    errors = validate_sst_math("1000.00", "8", "50.00", "1080.00")
    assert len(errors) == 2
    cols = [e["column"] for e in errors]
    assert "sst_amount" in cols
    assert "total_amount" in cols


# --- Full Integration Test ---
def test_full_csv_validation_integration(tmp_path):
    clean_out = str(tmp_path / "clean_test.csv")
    json_out = str(tmp_path / "errors_test.json")

    report = validate_invoice_csv(
        csv_path=DIRTY_TEST_CSV,
        msic_json_path=MSIC_TEST_JSON,
        clean_csv_out=clean_out,
        errors_json_out=json_out,
    )

    assert report["total_rows"] == 8
    assert report["valid_count"] == 4
    assert report["error_count"] == 4
    assert report["readiness_score"] == 50.0
    assert os.path.exists(clean_out)
    assert os.path.exists(json_out)
