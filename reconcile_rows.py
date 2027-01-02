
import sys
from pathlib import Path

import pandas as pd


# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"


# ==========================================
# 2. EXPECTED MONTHLY ROW COUNTS
# ==========================================

# Baseline captured from the original source files.
# Update these only when an authoritative source
# manifest or approved replacement is provided.

EXPECTED_MONTHLY_ROWS = {
    "PGA_gul_2025_12.csv": 580,
    "PGA_gul_2026_01.csv": 594,
    "PGA_gul_2026_02.csv": 604,
    "PGA_gul_2026_03.csv": 442,
    "PGA_gul_2026_04.csv": 327,
    "PGA_gul_2026_05.csv": 249,
    "PGA_gul_2026_06.csv": 126,
    "PGA_gul_2026_07.csv": 116,
    "PGA_gul_2026_08.csv": 128,
    "PGA_gul_2026_09.csv": 241,
    "PGA_gul_2026_10.csv": 323,
    "PGA_gul_2026_11.csv": 524
}

EXPECTED_TOTAL_ROWS = sum(
    EXPECTED_MONTHLY_ROWS.values()
)


# ==========================================
# 3. FIND AVAILABLE MONTHLY FILES
# ==========================================

if not RAW_DIR.exists():

    print("ERROR: Raw data folder not found.")
    sys.exit(1)

available_files = {
    file_path.name: file_path
    for file_path in RAW_DIR.glob("*.csv")
}

expected_files = list(EXPECTED_MONTHLY_ROWS.keys())

missing_files = [
    name for name in expected_files
    if name not in available_files
]

unexpected_files = sorted(
    set(available_files) - set(expected_files)
)

print("Expected monthly files:", len(expected_files))

print(
    "Expected files found:",
    len(expected_files) - len(missing_files)
)

print("Missing files:", len(missing_files))
print("Unexpected files:", len(unexpected_files))


# ==========================================
# 4. VALIDATE EACH MONTHLY ROW COUNT
# ==========================================

monthly_results = []

for file_name, expected_count in EXPECTED_MONTHLY_ROWS.items():

    if file_name not in available_files:

        print("\nMISSING:", file_name)

        monthly_results.append({
            "source_file": file_name,
            "expected_rows": expected_count,
            "actual_rows": "",
            "difference": "",
            "status": "MISSING",
            "reason": "Expected monthly file not found."
        })

        continue

    file_path = available_files[file_name]

    try:

        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig"
        )

    except Exception as error:

        print("\nREAD ERROR:", file_name)

        monthly_results.append({
            "source_file": file_name,
            "expected_rows": expected_count,
            "actual_rows": "",
            "difference": "",
            "status": "READ_ERROR",
            "reason": "Unable to read source file: "
                      + type(error).__name__
        })

        continue

    actual_count = len(df)

    difference = actual_count - expected_count

    if actual_count == expected_count:

        status = "MATCHED"
        reason = "Monthly row count matches baseline."

    else:

        status = "NOT_MATCHED"
        reason = "Monthly row count differs from baseline."

    print(
        f"\n{file_name}: "
        f"Expected={expected_count}, "
        f"Actual={actual_count}, "
        f"Status={status}"
    )

    monthly_results.append({
        "source_file": file_name,
        "expected_rows": expected_count,
        "actual_rows": actual_count,
        "difference": difference,
        "status": status,
        "reason": reason
    })


# ==========================================
# 5. REPORT UNEXPECTED FILES
# ==========================================

for file_name in unexpected_files:

    print("\nUNEXPECTED FILE:", file_name)

    file_path = available_files[file_name]

    try:

        df = pd.read_csv(
            file_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig"
        )

        actual_count = len(df)

        reason = "Not included in expected monthly baseline."

    except Exception as error:

        actual_count = ""
        reason = (
            "Unexpected file could not be read: "
            + type(error).__name__
        )

    monthly_results.append({
        "source_file": file_name,
        "expected_rows": "",
        "actual_rows": actual_count,
        "difference": "",
        "status": "UNEXPECTED_FILE",
        "reason": reason
    })


# ==========================================
# 6. CALCULATE TOTAL RECONCILIATION
# ==========================================

expected_total = EXPECTED_TOTAL_ROWS

actual_total = sum(
    result["actual_rows"]
    for result in monthly_results
    if result["source_file"] in EXPECTED_MONTHLY_ROWS
    and isinstance(result["actual_rows"], int)
)

monthly_counts_match = (
    len(missing_files) == 0
    and len(unexpected_files) == 0
    and all(
        result["status"] == "MATCHED"
        for result in monthly_results
        if result["source_file"] in EXPECTED_MONTHLY_ROWS
    )
)

total_difference = actual_total - expected_total

if monthly_counts_match and total_difference == 0:

    overall_status = "MATCHED"

else:

    overall_status = "NOT_MATCHED"


# Add overall summary
monthly_results.append({
    "source_file": "TOTAL",
    "expected_rows": expected_total,
    "actual_rows": actual_total,
    "difference": total_difference,
    "status": overall_status,
    "reason": "Overall monthly reconciliation result."
})


# ==========================================
# 7. SAVE RECONCILIATION REPORT
# ==========================================

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

report = pd.DataFrame(monthly_results)

report_path = (
    REPORT_DIR / "row_count_reconciliation.csv"
)

report.to_csv(
    report_path,
    index=False
)


# ==========================================
# 8. FINAL SUMMARY
# ==========================================

matched_months = sum(
    result["status"] == "MATCHED"
    for result in monthly_results
    if result["source_file"] in EXPECTED_MONTHLY_ROWS
)

print("\n" + "=" * 50)
print("ROW COUNT RECONCILIATION SUMMARY")
print("=" * 50)

print("Expected monthly files:", len(expected_files))
print("Found monthly files:", len(expected_files) - len(missing_files))
print("Missing files:", len(missing_files))
print("Unexpected files:", len(unexpected_files))

print("Monthly counts matched:", matched_months)

print("Expected total rows:", expected_total)
print("Actual total rows:", actual_total)
print("Difference:", total_difference)

print("Final status:", overall_status)

print("\nReport saved:", report_path)

if overall_status != "MATCHED":

    print("\nRECONCILIATION FAILED.")
    sys.exit(1)

else:

    print("\nRECONCILIATION PASSED.")
