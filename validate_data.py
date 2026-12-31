
import re
import sys
from datetime import datetime, date
from pathlib import Path

import pandas as pd


# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

RULES_FILE = BASE_DIR / "validation_rules.csv"
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"


# ==========================================
# 2. LOAD VALIDATION RULES
# ==========================================

if not RULES_FILE.exists():
    print("ERROR: validation_rules.csv not found.")
    sys.exit(1)

rules = pd.read_csv(
    RULES_FILE,
    dtype=str,
    keep_default_na=False
)

if "column" not in rules.columns:
    print("ERROR: column field missing in rules file.")
    sys.exit(1)

EXPECTED_COLUMNS = rules["column"].str.strip().tolist()

print("Validation rules loaded:", len(EXPECTED_COLUMNS))


# ==========================================
# 3. APPROVED VALUES AND DATE FORMATS
# ==========================================

SOURCE_START = date(2025, 12, 1)
SOURCE_END = date(2026, 11, 30)

ALLOWED_TYPES = {
    "aavak", "purchase", "patti", "vikri", "sale"
}

ALLOWED_UNITS = {
    "qtl", "box", "kg"
}

ALLOWED_COMMISSION = {2.5, 3.0}

DATE_FORMATS = [
    "%Y-%m-%d",
    "%d-%b-%y",
    "%d-%b-%Y",
    "%d-%m-%Y",
    "%d-%m-%y",
    "%d/%m/%Y",
    "%d/%m/%y"
]


# ==========================================
# 4. DATE VALIDATION FUNCTION
# ==========================================

def parse_source_date(value):

    value = str(value).strip()

    if value == "":
        return None

    for date_format in DATE_FORMATS:

        try:
            return datetime.strptime(
                value, date_format
            ).date()

        except ValueError:
            continue

    return None


# ==========================================
# 5. NUMERIC VALIDATION FUNCTION
# ==========================================

def get_number(value):

    number = pd.to_numeric(
        str(value).strip(),
        errors="coerce"
    )

    if pd.isna(number):
        return None

    return float(number)


# ==========================================
# 6. COLUMN VALIDATION FUNCTION
# ==========================================

def validate_value(column, value):

    text = str(value).strip()

    # Transaction number
    if column == "TXN_NO":

        if text == "":
            return "Transaction number is required."

    # Transaction date
    elif column == "TXN_DATE":

        parsed_date = parse_source_date(text)

        if parsed_date is None:
            return "Invalid calendar date."

        if not SOURCE_START <= parsed_date <= SOURCE_END:
            return "Date outside approved source period."

    # Transaction type
    elif column == "TYPE":

        if text.lower() not in ALLOWED_TYPES:
            return "Invalid transaction type."

    # Party code: blank is allowed
    elif column == "PARTY_CODE":
        pass

    # Party name: required in raw source
    elif column == "PARTY_NAME":

        if text == "":
            return "Party name is missing."

    # Mobile: blank allowed, otherwise ten digits
    elif column == "MOBILE":

        if text != "" and not re.fullmatch(
            r"[0-9]{10}", text
        ):
            return "Mobile number must contain 10 digits."

    # Optional text columns
    elif column in ["VILLAGE", "MARKET", "REMARKS"]:
        pass

    # Variety and grade
    elif column in ["VARIETY", "GRADE"]:

        if text == "":
            return "Required value is missing."

    # Numeric columns
    elif column in ["QTY", "RATE", "AMOUNT"]:

        number = get_number(text)

        if number is None:
            return "Value must be numeric."

        if number <= 0:
            return "Value must be greater than zero."

    # Unit
    elif column == "UNIT":

        if text.lower() not in ALLOWED_UNITS:
            return "Invalid quantity unit."

    # Payment date: blank remains missing
    elif column == "PAY_DATE":

        if text != "" and parse_source_date(text) is None:
            return "Invalid payment date. Do not estimate missing dates."

    # Commission
    elif column == "COMMISSION":

        if text != "":

            commission_text = text.replace("%", "").strip()
            number = get_number(commission_text)

            if number not in ALLOWED_COMMISSION:
                return "Commission must be 2.5 or 3 percent."

    # Hamali
    elif column == "HAMALI":

        if text != "":

            hamali_text = re.sub(
                r"^Rs\.?\s*",
                "",
                text,
                flags=re.IGNORECASE
            )

            number = get_number(hamali_text)

            if number is None or number <= 0:
                return "Hamali must be a positive numeric amount."

    return None


# ==========================================
# 7. FIND MONTHLY FILES
# ==========================================

if not RAW_DIR.exists():

    print("ERROR: data/raw folder not found.")
    sys.exit(1)

csv_files = sorted(RAW_DIR.glob("*.csv"))

if not csv_files:

    print("ERROR: No CSV files found.")
    sys.exit(1)

print("Monthly files found:", len(csv_files))


# ==========================================
# 8. VALIDATE EVERY MONTHLY FILE
# ==========================================

validation_report = []
loaded_frames = []

any_failure = False

for file_path in csv_files:

    print("\n" + "=" * 55)
    print("FILE:", file_path.name)
    print("=" * 55)

    try:

        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig"
        )

    except Exception as error:

        print("FILE LOAD FAILED:", type(error).__name__)

        validation_report.append({
            "source_file": file_path.name,
            "column": "FILE_LOAD",
            "status": "FAIL",
            "invalid_count": "",
            "invalid_source_rows": "",
            "reason": "File could not be read."
        })

        any_failure = True
        continue

    print("Rows:", len(df))
    print("Columns:", len(df.columns))

    # Check file structure
    if list(df.columns) == EXPECTED_COLUMNS:

        print("Schema check: PASSED")

    else:

        print("Schema check: FAILED")

        validation_report.append({
            "source_file": file_path.name,
            "column": "SCHEMA",
            "status": "FAIL",
            "invalid_count": "",
            "invalid_source_rows": "",
            "reason": "Column names or order do not match."
        })

        any_failure = True

    # Keep source file and row number for reports
    tagged_df = df.copy()

    tagged_df["_SOURCE_FILE"] = file_path.name
    tagged_df["_SOURCE_ROW"] = range(2, len(df) + 2)

    loaded_frames.append(tagged_df)

    # Validate each expected column
    for column in EXPECTED_COLUMNS:

        if column not in df.columns:

            print(column, ": FAIL - column missing")

            validation_report.append({
                "source_file": file_path.name,
                "column": column,
                "status": "FAIL",
                "invalid_count": "",
                "invalid_source_rows": "",
                "reason": "Expected column is missing."
            })

            any_failure = True
            continue

        invalid_rows = []
        reasons = []

        for row_number, value in enumerate(
            df[column], start=2
        ):

            reason = validate_value(column, value)

            if reason is not None:

                invalid_rows.append(row_number)
                reasons.append(reason)

        # Print result without printing actual cell values
        if invalid_rows:

            print(
                f"{column}: FAIL - "
                f"{len(invalid_rows)} invalid rows"
            )

            validation_report.append({
                "source_file": file_path.name,
                "column": column,
                "status": "FAIL",
                "invalid_count": len(invalid_rows),
                "invalid_source_rows": ";".join(
                    map(str, invalid_rows)
                ),
                "reason": " | ".join(sorted(set(reasons)))
            })

            any_failure = True

        else:

            print(f"{column}: PASS - 0 invalid rows")

            validation_report.append({
                "source_file": file_path.name,
                "column": column,
                "status": "PASS",
                "invalid_count": 0,
                "invalid_source_rows": "",
                "reason": "All values passed."
            })


# ==========================================
# 9. FIND EXACT DUPLICATES AND TEST ROWS
# ==========================================

issue_rows = []

if loaded_frames:

    all_data = pd.concat(
        loaded_frames,
        ignore_index=True
    )

    source_columns = [
        column for column in EXPECTED_COLUMNS
        if column in all_data.columns
    ]

    # Exact duplicates across all source columns
    exact_duplicate_mask = all_data[
        source_columns
    ].duplicated(keep=False)

    for index in all_data.index[exact_duplicate_mask]:

        issue_rows.append({
            "source_file": all_data.at[index, "_SOURCE_FILE"],
            "source_row_number": all_data.at[index, "_SOURCE_ROW"],
            "issue_type": "EXACT_DUPLICATE",
            "reason": "Exact match across all source columns. Review before setting aside."
        })

    # Repeated transaction numbers are separately reported
    if "TXN_NO" in all_data.columns:

        transaction_numbers = (
            all_data["TXN_NO"].astype(str).str.strip()
        )

        nonblank = transaction_numbers.ne("")

        repeated_mask = (
            nonblank
            & transaction_numbers.duplicated(keep=False)
        )

        for index in all_data.index[repeated_mask]:

            issue_rows.append({
                "source_file": all_data.at[index, "_SOURCE_FILE"],
                "source_row_number": all_data.at[index, "_SOURCE_ROW"],
                "issue_type": "REPEATED_TXN_NO_REVIEW",
                "reason": "Transaction number occurs more than once. Not automatically an exact duplicate."
            })

    # Identify explicit TEST markers without printing field values
    test_mask = all_data[source_columns].apply(
        lambda column: column.astype(str).str.contains(
            r"\btest\b",
            case=False,
            regex=True,
            na=False
        )
    ).any(axis=1)

    for index in all_data.index[test_mask]:

        issue_rows.append({
            "source_file": all_data.at[index, "_SOURCE_FILE"],
            "source_row_number": all_data.at[index, "_SOURCE_ROW"],
            "issue_type": "TEST_ROW",
            "reason": "Explicit TEST marker found in this row."
        })


# ==========================================
# 10. SAVE VALIDATION REPORTS
# ==========================================

REPORT_DIR.mkdir(exist_ok=True)

validation_report_path = (
    REPORT_DIR / "validation_results.csv"
)

duplicate_report_path = (
    REPORT_DIR / "duplicate_test_rows.csv"
)

# Save column validation results
pd.DataFrame(validation_report).to_csv(
    validation_report_path,
    index=False
)

# Save duplicate and test row details
issue_columns = [
    "source_file",
    "source_row_number",
    "issue_type",
    "reason"
]

pd.DataFrame(
    issue_rows,
    columns=issue_columns
).to_csv(
    duplicate_report_path,
    index=False
)


# ==========================================
# 11. FINAL SUMMARY
# ==========================================

print("\n" + "=" * 55)
print("VALIDATION REPORTS CREATED")
print("=" * 55)

print("Validation report:", validation_report_path)
print("Duplicate/test report:", duplicate_report_path)

issue_counts = pd.Series(
    [row["issue_type"] for row in issue_rows]
).value_counts()

for issue_type in [
    "EXACT_DUPLICATE",
    "REPEATED_TXN_NO_REVIEW",
    "TEST_ROW"
]:

    print(
        f"{issue_type}: "
        f"{int(issue_counts.get(issue_type, 0))}"
    )

if any_failure:

    print("\nVALIDATION FAILED.")

    print(
        "Review validation_results.csv "
        "before continuing downstream processing."
    )

    sys.exit(1)

else:

    print("\nVALIDATION PASSED.")

    print("All column checks passed for every loaded file.")
