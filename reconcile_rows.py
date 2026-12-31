
import pandas as pd
from pathlib import Path

# 1. Project folder
BASE_DIR = Path(__file__).resolve().parent

# 2. Raw data folder
RAW_DIR = BASE_DIR / "data" / "raw"

# 3. Reports folder
REPORT_DIR = BASE_DIR / "reports"

# 4. Expected BRD source total
EXPECTED_TOTAL_ROWS = 4254

# 5. Find monthly CSV files
csv_files = sorted(RAW_DIR.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError("No monthly CSV files found.")

print("Monthly files found:", len(csv_files))

# 6. Store row counts
monthly_results = []

for file_path in csv_files:

    # Read source file without modifying it
    df = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False
    )

    row_count = len(df)

    monthly_results.append({
        "source_file": file_path.name,
        "row_count": row_count,
        "status": "COUNTED"
    })

    print(file_path.name, ":", row_count, "rows")

# 7. Calculate total rows
actual_total = sum(
    item["row_count"] for item in monthly_results
)

# 8. Compare with BRD total
if len(csv_files) == 12 and actual_total == EXPECTED_TOTAL_ROWS:
    reconciliation_status = "MATCHED"
else:
    reconciliation_status = "NOT_MATCHED"

# 9. Add total summary
monthly_results.append({
    "source_file": "TOTAL",
    "row_count": actual_total,
    "status": reconciliation_status
})

# 10. Save reconciliation report
REPORT_DIR.mkdir(parents=True, exist_ok=True)

report = pd.DataFrame(monthly_results)

report_path = REPORT_DIR / "row_count_reconciliation.csv"

report.to_csv(report_path, index=False)

# 11. Final summary
print("\n------------------------------")
print("ROW COUNT RECONCILIATION")
print("------------------------------")

print("Expected rows:", EXPECTED_TOTAL_ROWS)
print("Actual rows:", actual_total)
print("Monthly files:", len(csv_files))
print("Status:", reconciliation_status)

print("\nReport saved:", report_path)
