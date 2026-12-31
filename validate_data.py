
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
# 2. EXPECTED MONTHLY FILES
# ==========================================

EXPECTED_FILES = [
    "PGA_gul_2025_12.csv",
    "PGA_gul_2026_01.csv",
    "PGA_gul_2026_02.csv",
    "PGA_gul_2026_03.csv",
    "PGA_gul_2026_04.csv",
    "PGA_gul_2026_05.csv",
    "PGA_gul_2026_06.csv",
    "PGA_gul_2026_07.csv",
    "PGA_gul_2026_08.csv",
    "PGA_gul_2026_09.csv",
    "PGA_gul_2026_10.csv",
    "PGA_gul_2026_11.csv"
]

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

# Detect both TEST and DEMO markers
TEST_DEMO_PATTERN = re.compile(
    r"\b(?:TEST|DEMO)\b",
    re.IGNORECASE
)


# ==========================================
# 3. LOAD VALIDATION RULES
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
    print("ERROR: Column field missing in rules file.")
    sys.exit(1)

EXPECTED_COLUMNS = rules["column"].str.strip().tolist()

if not EXPECTED_COLUMNS:
    print("ERROR: No validation columns found.")
    sys.exit(1)

print("Validation rules loaded:", len(EXPECTED_COLUMNS))


# ==========================================
# 4. DATE VALIDATION FUNCTION
# ==========================================

def parse_source_date(value):

    text = str(value).strip()

    if text == "":
        return None

    for date_format in DATE_FORMATS:

        try:
            return datetime.strptime(
                text, date_format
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

    number = float(number)

    if not pd.notna(number) or abs(number) == float("inf"):
        return None

    return number


# ==========================================
# 6. COLUMN VALUE VALIDATION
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

    # Party code
    elif column == "PARTY_CODE":
        pass

    # Party name
    elif column == "PARTY_NAME":

        if text == "":
            return "Party name is missing."

    # Mobile number
    elif column == "MOBILE":

        if text != "" and re.fullmatch(
            r"[0-9]{10}", text
        ) is None:

            return "Mobile number must contain 10 digits."

    # Optional text fields
    elif column in ["VILLAGE", "MARKET", "REMARKS"]:
        pass

    # Variety and grade
    elif column in ["VARIETY", "GRADE"]:

        if text == "":
            return "Required value is missing."

    # Numeric fields
    elif column in ["QTY", "RATE", "AMOUNT"]:

        number = get_number(text)

        if number is None:
            return "Value must be numeric."

        if number <= 0:
            return "Value must be greater than zero."

    # Quantity unit
    elif column == "UNIT":

        if text.lower() not in ALLOWED_UNITS:
            return "Invalid quantity unit."

    # Payment date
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
# 7. VERIFY EXPECTED MONTHLY FILES
# ==========================================

if not RAW_DIR.exists():

    print("ERROR: data/raw folder not found.")
    sys.exit(1)

available_files = {
    file_path.name: file_path
    for file_path in RAW_DIR.glob("*.csv")
}

missing_files = [
    name for name in EXPECTED_FILES
    if name not in available_files
]

unexpected_files = sorted(
    set(available_files) - set(EXPECTED_FILES)
)

# Process expected files only
csv_files = [
    available_files[name]
    for name in EXPECTED_FILES
    if name in available_files
]

print("\nExpected monthly files:", len(EXPECTED_FILES))
print("Monthly files found:", len(csv_files))

if missing_files:

    print("\nMISSING MONTHLY FILES:")

    for name in missing_files:
        print("MISSING:", name)

if unexpected_files:

    print("\nUNEXPECTED FILES:")

    for name in unexpected_files:
        print("UNEXPECTED:", name)


# ==========================================
# 8. VALIDATE EVERY MONTHLY FILE
# ==========================================

validation_report = []
loaded_frames = []

any_failure = bool(missing_files or unexpected_files)

# Record missing files
for name in missing_files:

    validation_report.append({
        "source_file": name,
        "column": "FILE_PRESENCE",
        "status": "FAIL",
        "invalid_count": "",
        "invalid_source_rows": "",
        "reason": "Expected monthly source file is missing."
    })

# Record unexpected files
for name in unexpected_files:

    validation_report.append({
        "source_file": name,
        "column": "FILE_PRESENCE",
        "status": "FAIL",
        "invalid_count": "",
        "invalid_source_rows": "",
        "reason": "Unexpected CSV file found in raw folder."
    })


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

    # Schema check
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

    # Store source information
    tagged_df = df.copy()

    tagged_df["_SOURCE_FILE"] = file_path.name
    tagged_df["_SOURCE_ROW"] = range(2, len(df) + 2)

    loaded_frames.append(tagged_df)

    # Validate each column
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
# 9. IDENTIFY EXACT DUPLICATES
# ==========================================

issue_rows = []

exact_duplicate_affected_count = 0
exact_duplicate_extra_copies = 0
repeated_txn_no_count = 0
test_demo_count = 0

if loaded_frames:

    all_data = pd.concat(
        loaded_frames,
        ignore_index=True
    )

    source_columns = [
        column for column in EXPECTED_COLUMNS
        if column in all_data.columns
    ]

    if source_columns:

        # All rows belonging to duplicate groups
        affected_mask = all_data[
            source_columns
        ].duplicated(keep=False)

        # Later copies only; first occurrence is retained
        extra_copy_mask = all_data[
            source_columns
        ].duplicated(keep="first")

        exact_duplicate_affected_count = int(
            affected_mask.sum()
        )

        exact_duplicate_extra_copies = int(
            extra_copy_mask.sum()
        )

        for index in all_data.index[affected_mask]:

            if extra_copy_mask.loc[index]:

                issue_type = "EXACT_DUPLICATE_COPY_TO_SET_ASIDE"

                reason = (
                    "Later exact duplicate copy. "
                    "Keep first occurrence and set this copy aside."
                )

            else:

                issue_type = "EXACT_DUPLICATE_KEEP_FIRST"

                reason = (
                    "First occurrence of exact duplicate group. "
                    "Keep this row; review later copies."
                )

            issue_rows.append({
                "source_file": all_data.at[index, "_SOURCE_FILE"],
                "source_row_number": all_data.at[index, "_SOURCE_ROW"],
                "issue_type": issue_type,
                "reason": reason
            })


    # ==========================================
    # 10. REPEATED TRANSACTION NUMBERS
    # ==========================================

    if "TXN_NO" in all_data.columns:

        transaction_numbers = (
            all_data["TXN_NO"].astype(str).str.strip()
        )

        nonblank = transaction_numbers.ne("")

        repeated_mask = (
            nonblank
            & transaction_numbers.duplicated(keep=False)
        )

        repeated_txn_no_count = int(
            repeated_mask.sum()
        )

        for index in all_data.index[repeated_mask]:

            issue_rows.append({
                "source_file": all_data.at[index, "_SOURCE_FILE"],
                "source_row_number": all_data.at[index, "_SOURCE_ROW"],
                "issue_type": "REPEATED_TXN_NO_REVIEW",
                "reason": (
                    "Transaction number occurs more than once. "
                    "Not automatically an exact duplicate."
                )
            })


    # ==========================================
    # 11. DETECT TEST AND DEMO ROWS
    # ==========================================

    if source_columns:

        test_demo_mask = all_data[source_columns].apply(
            lambda column: column.astype(str).str.contains(
                TEST_DEMO_PATTERN,
                na=False
            )
        ).any(axis=1)

        test_demo_count = int(test_demo_mask.sum())

        for index in all_data.index[test_demo_mask]:

            issue_rows.append({
                "source_file": all_data.at[index, "_SOURCE_FILE"],
                "source_row_number": all_data.at[index, "_SOURCE_ROW"],
                "issue_type": "TEST_OR_DEMO_ROW",
                "reason": "Explicit TEST or DEMO marker found in this row."
            })


# ==========================================
# 12. SAVE REPORTS
# ==========================================

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

validation_report_path = (
    REPORT_DIR / "validation_results.csv"
)

duplicate_report_path = (
    REPORT_DIR / "duplicate_test_rows.csv"
)

# Save validation results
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
# 13. FINAL SUMMARY
# ==========================================

print("\n" + "=" * 55)
print("VALIDATION REPORTS CREATED")
print("=" * 55)

print("Validation report:", validation_report_path)
print("Duplicate/test report:", duplicate_report_path)

print("\nMONTHLY FILE CHECK")
print("Expected files:", len(EXPECTED_FILES))
print("Files found:", len(csv_files))
print("Missing files:", len(missing_files))
print("Unexpected files:", len(unexpected_files))

print("\nDUPLICATE AND TEST SUMMARY")
print(
    "Exact duplicate rows affected:",
    exact_duplicate_affected_count
)

print(
    "Exact duplicate extra copies to set aside:",
    exact_duplicate_extra_copies
)

print(
    "Repeated transaction-number rows:",
    repeated_txn_no_count
)

print(
    "TEST/DEMO rows:",
    test_demo_count
)

if any_failure:

    print("\nVALIDATION FAILED.")

    print(
        "Review validation_results.csv "
        "before downstream processing."
    )

    sys.exit(1)

else:

    print("\nVALIDATION PASSED.")

    print("All expected files and column checks passed.")
