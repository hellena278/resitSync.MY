import json
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Any, Dict, List, Set, Tuple
from pathlib import Path


import pandas as pd

# LHDN TIN Validation Patterns (Rule A)
INDIVIDUAL_TIN_PATTERN = re.compile(r"^IG\d{10,12}$")
COMPANY_TIN_PATTERN = re.compile(
    r"^(C|CS|D|E|F|FA|PT|TA|TC|TN|TR|TP|J|LE)\d{10,12}$"
)
GENERAL_PUBLIC_TIN_SET: Set[str] = {
    "EI00000000010",
    "EI00000000020",
    "EI00000000030",
    "EI00000000040",
}

# Mandatory Fields (Rule C)
MANDATORY_BUYER_COLUMNS = [
    "buyer_name",
    "brn_nric",
    "address",
    "state",
    "phone",
]
REQUIRED_CSV_HEADERS: Set[str] = {   # Upgraded
    "invoice_no", "buyer_name", "tin", "brn_nric", "address",
    "state", "phone", "msic_code", "subtotal", "sst_rate",
    "sst_amount", "total_amount",
}

VALID_MY_STATES: Set[str] = {
    "JOHOR", "KEDAH", "KELANTAN", "MELAKA", "NEGERI SEMBILAN",
    "PAHANG", "PULAU PINANG", "PENANG", "PERAK", "PERLIS",
    "SABAH", "SARAWAK", "SELANGOR", "TERENGGANU",
    "KUALA LUMPUR", "WP KUALA LUMPUR", "LABUAN", "WP LABUAN",
    "PUTRAJAYA", "WP PUTRAJAYA",
}

MY_PHONE_PATTERN = re.compile(r"^(\+?60|0)[1-9]\d{7,9}$")





def load_msic_codes(json_path: str) -> Set[str]:
    """Load MSIC JSON file and return a set of valid 5-digit code strings."""
    with open(json_path, "r", encoding="utf-8") as f:
        data: Dict[str, str] = json.load(f)
    return set(data.keys())


def normalize_field(val: Any) -> str:
    """Trim leading/trailing whitespace and handle NaNs."""
    if pd.isna(val) or val is None:
        return ""
    return str(val).strip()


def normalize_identifier(val: Any) -> str:
    """Normalize TIN and BRN/NRIC by stripping hyphens and converting to uppercase."""
    raw = normalize_field(val)
    return raw.replace("-", "").upper()


def validate_tin(tin: str) -> Tuple[bool, str]:
    """Rule A: Check if TIN matches LHDN patterns (Individual, Company, or Foreign Fallback)."""
    if not tin:
        return False, "TIN is missing or blank."

    if (
        INDIVIDUAL_TIN_PATTERN.match(tin)
        or COMPANY_TIN_PATTERN.match(tin)
        or tin in GENERAL_PUBLIC_TIN_SET
    ):
        return True, ""

    return (
        False,
        f"Invalid LHDN TIN format '{tin}'. Must be IG/C/CS... with 10-12 digits or EI00000000010-40.",
    )


def validate_msic(msic: str, valid_msic_set: Set[str]) -> Tuple[bool, str]:
    """Rule B: Check if 5-digit MSIC code exists in the official LHDN dataset."""
    if not msic:
        return False, "MSIC code is missing."

    if not re.match(r"^\d{5}$", msic):
        return False, f"MSIC code '{msic}' must be exactly a 5-digit numeric string."

    if msic not in valid_msic_set:
        return False, f"MSIC code '{msic}' is not present in official LHDN lookup table."

    return True, ""


def validate_mandatory_fields(row: Dict[str, Any]) -> List[Dict[str, str]]:
    """Rule C: Verify required buyer identification, address, and phone columns."""
    errors = []
    for col in MANDATORY_BUYER_COLUMNS:
        val = normalize_field(row.get(col))
        if not val or val.upper() == "NAN":
            errors.append(
                {
                    "column": col,
                    "message": f"Mandatory buyer field '{col}' is missing or blank.",
                    "fix_hint": f"Provide a valid value for {col}.",
                }
            )
    return errors


def validate_sst_math(
    subtotal_str: str,
    sst_rate_str: str,
    sst_amount_str: str,
    total_amount_str: str,
) -> List[Dict[str, str]]:
    """Rule D: Verify SST calculation and grand total using exact Decimal arithmetic."""
    errors = []
    try:
        subtotal = Decimal(subtotal_str)
        sst_rate = Decimal(sst_rate_str)
        sst_amount = Decimal(sst_amount_str)
        total_amount = Decimal(total_amount_str)
    except (InvalidOperation, TypeError):
        errors.append(
            {
                "column": "financial_fields",
                "message": "Non-numeric string provided in financial columns.",
                "fix_hint": "Ensure subtotal, sst_rate, sst_amount, and total_amount are valid numbers.",
            }
        )
        return errors

    # Check 1: Subtotal + SST Amount == Total Amount (Tolerance <= RM0.01)
    calculated_total = subtotal + sst_amount
    if abs(calculated_total - total_amount) > Decimal("0.01"):
        errors.append(
            {
                "column": "total_amount",
                "message": (
                    f"Total mismatch: subtotal ({subtotal}) + sst_amount ({sst_amount}) = "
                    f"{calculated_total}, but total_amount is {total_amount}."
                ),
                "fix_hint": "Recalculate total_amount = subtotal + sst_amount.",
            }
        )

    # Check 2: SST Amount == Subtotal * (SST Rate / 100) (Tolerance <= RM0.01)
    expected_sst = (subtotal * (sst_rate / Decimal("100"))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    if abs(expected_sst - sst_amount) > Decimal("0.01"):
        errors.append(
            {
                "column": "sst_amount",
                "message": f"SST math mismatch: expected {expected_sst} for rate {sst_rate}%, but found {sst_amount}.",
                "fix_hint": f"Update sst_amount to {expected_sst}.",
            }
        )

    return errors


def validate_invoice_csv(
    csv_path: str,
    msic_json_path: str,
    clean_csv_out: str = "clean_myinvois.csv",
    errors_json_out: str = "validation_errors.json",
) -> Dict[str, Any]:
    """Main execution function: processes CSV row-by-row and outputs clean CSV + error report."""
    valid_msic_set = load_msic_codes(msic_json_path)

    # Load CSV enforcing dtype=str to preserve leading zeros in TIN, MSIC, NRIC
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    missing_cols = REQUIRED_CSV_HEADERS - set(df.columns)
    if missing_cols:
        raise ValueError(f"Invalid CSV schema. Missing columns: {sorted(missing_cols)}")


    valid_rows = []
    report_rows = []
    total_rows = len(df)
    valid_count = 0
    error_count = 0
    seen_invoices: Set[str] = set()

    for idx, raw_row in df.iterrows():
        row_num = idx + 1
        row_dict = raw_row.to_dict()
        row_errors: List[Dict[str, str]] = []

        # 1. Normalize Row Data
        norm_tin = normalize_identifier(row_dict.get("tin"))
        norm_brn = normalize_identifier(row_dict.get("brn_nric"))
        norm_msic = normalize_field(row_dict.get("msic_code"))

        normalized_row = {
            **row_dict,
            "tin": norm_tin,
            "brn_nric": norm_brn,
            "msic_code": norm_msic,
        }

        # Rule A: TIN Format
        is_tin_valid, tin_msg = validate_tin(norm_tin)
        if not is_tin_valid:
            row_errors.append(
                {
                    "column": "tin",
                    "message": tin_msg,
                    "fix_hint": "Check buyer TIN prefix (IG/C/CS...) or fallback EI00000000010.",
                }
            )

        # Rule B: MSIC Code Lookup
        is_msic_valid, msic_msg = validate_msic(norm_msic, valid_msic_set)
        if not is_msic_valid:
            row_errors.append(
                {
                    "column": "msic_code",
                    "message": msic_msg,
                    "fix_hint": "Provide a valid 5-digit LHDN MSIC activity code.",
                }
            )

        # Rule C: Mandatory Buyer Fields
        mandatory_errors = validate_mandatory_fields(normalized_row)
        row_errors.extend(mandatory_errors)

        # Rule D: SST & Financial Math
        math_errors = validate_sst_math(
            subtotal_str=normalize_field(row_dict.get("subtotal")),
            sst_rate_str=normalize_field(row_dict.get("sst_rate")),
            sst_amount_str=normalize_field(row_dict.get("sst_amount")),
            total_amount_str=normalize_field(row_dict.get("total_amount")),
        )
        row_errors.extend(math_errors)
        
        # Rule E: Duplicate Invoice Number in Batch
        inv_no = normalize_field(row_dict.get("invoice_no")).upper()
        if inv_no in seen_invoices:
            row_errors.append(
                {
                    "column": "invoice_no",
                    "message": f"Duplicate invoice_no '{inv_no}' found in this upload batch.",
                    "fix_hint": "Remove duplicate row or assign a unique invoice number.",
                }
            )
        elif inv_no:
            seen_invoices.add(inv_no)

# Rule F: Valid Malaysian State & Phone Format
        norm_state = normalize_field(row_dict.get("state")).upper()
        if norm_state and norm_state not in VALID_MY_STATES:
            row_errors.append(
                {
                    "column": "state",
                    "message": f"Invalid Malaysian state '{norm_state}'.",
                    "fix_hint": "Use an official Malaysian state or Federal Territory (e.g., Selangor, Kuala Lumpur, Terengganu).",
                }
            )

        norm_phone = normalize_identifier(row_dict.get("phone")).replace(" ", "")
        if norm_phone and not MY_PHONE_PATTERN.match(norm_phone):
            row_errors.append(
                {
                    "column": "phone",
                    "message": f"Invalid Malaysian phone format '{norm_phone}'.",
                    "fix_hint": "Use +60XXXXXXXXX or 01XXXXXXXX format.",
                }
            )


        # Record Status
        is_row_valid = len(row_errors) == 0
        if is_row_valid:
            valid_count += 1
            valid_rows.append(normalized_row)
        else:
            error_count += 1

        report_rows.append(
            {
                "row_number": row_num,
                "invoice_no": normalized_row.get("invoice_no", f"ROW-{row_num}"),
                "is_valid": is_row_valid,
                "errors": row_errors,
                "normalized_fields": normalized_row,
            }
        )

    readiness_score = (
        round((valid_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
    )

    summary_report = {
        "total_rows": total_rows,
        "valid_count": valid_count,
        "error_count": error_count,
        "readiness_score": readiness_score,
        "rows": report_rows,
    }

    # Write Outputs
    if valid_rows:
        clean_df = pd.DataFrame(valid_rows)
        clean_df.to_csv(clean_csv_out, index=False)
    else:
        pd.DataFrame(columns=df.columns).to_csv(clean_csv_out, index=False)

    with open(errors_json_out, "w", encoding="utf-8") as f:
        json.dump(summary_report, f, indent=2)

    return summary_report


if __name__ == "__main__":
    # Finds the 'backend' folder automatically no matter where you run Python from
    BACKEND_DIR = Path(__file__).resolve().parent.parent

    report = validate_invoice_csv(
        csv_path=str(BACKEND_DIR / "data" / "dirty_invoices.csv"),
        msic_json_path=str(BACKEND_DIR / "data" / "msic_codes.json"),
        clean_csv_out=str(BACKEND_DIR / "data" / "clean_myinvois.csv"),
        errors_json_out=str(BACKEND_DIR / "data" / "validation_errors.json"),
    )
    print(f"Validation Complete! Readiness Score: {report['readiness_score']}%")
    print(f"Valid Rows: {report['valid_count']} | Broken Rows: {report['error_count']}")

