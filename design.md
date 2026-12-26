# HarvestIQ Phase 1 – Design Document

**Client:** Panchganga Gul Adat, Kolhapur  
**Project:** HarvestIQ – Jaggery Auction and Commission Analytics  
**Release:** 1.0  
**Status:** Revised draft for client review  
**Prepared by:** HarvestIQ Project Team  
**Revision date:** 26 December 2026  

---

## 1. Purpose and Scope

This document describes the proposed data flow, database tables, source-row accounting, business measures, data validation controls, public market data integration, dashboard, testing approach, decisions, and project risks for HarvestIQ Phase 1.

The release covers twelve monthly Patti and Sale exports for December 2025 to November 2026, together with daily public jaggery (gur) market prices and arrivals for Kolhapur APMC. Forecasting is outside Release 1.0.

The objective is to provide reliable auction-price analysis, commission and Hamali measures, payment-delay tracking, trader-outstanding analysis, and the interest cost of paying farmers before traders pay the adat.

No unresolved business rule will be silently assumed. Client-confirmed rules are recorded in the decision log in Section 11.

## 2. Data Flow

**Input files**

- Twelve monthly Patti and Sale CSV exports provided by the client.
- Public daily Agmarknet prices and arrivals for gur at Kolhapur APMC.

**Cleaning and processing steps**

1. Preserve source files unchanged and keep client raw files outside version control.
2. Load each monthly file while retaining its filename and source-row number.
3. Standardise supported date formats, column names, transaction labels, and approved category mappings.
4. Convert quantities to quintals and rates to rupees per quintal using the BRD conversion rules.
5. Apply mandatory schema, missing-value, type, date, unit, rate, duplicate, test-row, category, and privacy checks.
6. Apply the client-confirmed Patti-to-Sale matching rule and record the match method for each pair.
7. Record each source row's disposition as matched, unmatched, retained outside the Patti-to-Sale matching process, or excluded, with a reason where applicable.

**Output tables and products**

- Clean Aavak and Vikri/Patti/Sale transaction records.
- Farmer, trader, pack, grade, and calendar dimensions.
- Daily public market prices and arrivals.
- Patti-to-Sale match bridge and row-disposition audit.
- Reusable commission, Hamali, payment, outstanding, interest, and price-analysis tables/views.
- Streamlit dashboard, findings report, and data quality note.

## 3. Data Sources and Handling

### 3.1 Client Transaction Files

The twelve monthly Patti and Sale files are the primary transaction sources.

- Load all twelve files as received; do not edit or re-save raw files manually.
- Keep raw client files outside version control.
- Record source filename, reporting month, ingestion date, and original row count.
- Retain source filename and source-row number through every transformation.
- Document every correction and the rule that caused it.
- Do not expose farmer names or mobile numbers in analytical outputs, reports, logs, screenshots, or the repository.

### 3.2 Public Market Data

The public market data source is Agmarknet, the Government of India's agricultural market information network. The planned source options are:

- Agmarknet official portal for wholesale prices and arrivals.
- CEDA Agri Market Data for historical Agmarknet data.
- Open Government Data platform (data.gov.in) for cross-checking and documented gap verification.

The main historical source will be selected and recorded before ingestion. Other sources will be used only for verification or documented gap handling.

Required information is daily minimum, maximum, and modal prices and arrivals for gur at Kolhapur APMC for December 2025 to November 2026. For every download, record the source name and location, download date, retrieval steps, market-name mapping, and missing days. Keep downloaded public data unchanged. Do not silently fill missing market dates.

Public prices are per quintal. Convert client transaction rates to rupees per quintal before comparison.

## 4. Proposed Database Tables and How They Are Built

DuckDB will be used for analytical storage and SQL transformations. Parquet will be used for persisted analytical datasets where appropriate. Python loading steps will read the unchanged source files, add source lineage, apply documented cleaning rules, and write the resulting tables.

| Table | How it is built and purpose |
|---|---|
| `raw_transactions` | Loaded from the twelve monthly files without changing source values; includes source filename, month, and source-row number. Kept in a protected local/raw-data area, not committed to the repository. |
| `row_disposition` | One audit record per source row, recording its final status, source reference, correction (if any), and exclusion or unmatched reason. |
| `clean_aavak` | Built from validated Aavak records after approved standardisation and unit conversion. |
| `clean_patti` | Built from validated Patti records; retains source lineage and matching status. |
| `clean_vikri` | Built from validated Vikri/Sale records after transaction-label standardisation and unit conversion. |
| `clean_purchase` | Built from validated Purchase records; retained separately from Patti-to-Sale matching unless a client-approved rule links them. |
| `dim_farmers` | Built using farmer codes only for analytical identification; names and mobile numbers are excluded from outputs. |
| `dim_traders` | Built from trader codes/identifiers for trader-level payment and outstanding analysis. |
| `dim_packs` | Stores pack categories and approved mappings from source values. Unconfirmed aliases are not silently merged. |
| `dim_grades` | Stores colour-grade categories and approved mappings from source values. |
| `dim_calendar` | Stores date attributes for daily, monthly, and yearly analysis. |
| `fact_market_daily` | Loaded from the selected Agmarknet-based source with date, market, commodity, variety/grade reference, minimum, maximum, modal price, arrivals, and source lineage. |
| `bridge_patti_sale` | Stores the Patti-to-Sale pair, match method (`exact_key` or `oldest_unmatched_patti`), and both source-row references. A Patti row cannot be reused. |
| `measure_commission_hamali` | Stores reusable commission and Hamali measures by pack, grade, and month, using confirmed rules. |
| `measure_payments_outstanding` | Stores payment timing, month-end trader outstanding, and early-payment interest measures. |
| `validation_results` | Records each validation check, pass/fail result, affected row count, and processing run. |

Exact columns, keys, and relationships will be finalised after source profiling. Each measure will be defined once in documented SQL and reused by the dashboard and reports.

## 5. Patti-to-Sale Matching Rule

The client-confirmed matching rule is:

1. First match a farmer Patti to a trader Sale/Vikri record when **transaction date, pack, grade, and quantity** are the same. Quantity is compared after conversion to the common unit, quintals.
2. If no Sale/Vikri record meets all four matching fields, assign the **oldest unmatched Patti** to that Sale/Vikri record (oldest by Patti transaction date; source-row order is retained as the deterministic tie-breaker).
3. A Patti record can be matched only once. Every pair records whether it was an exact-key match or an oldest-unmatched-Patti fallback.
4. If no unmatched Patti remains for a Sale/Vikri record, record that Sale/Vikri row as unmatched. Unmatched Patti rows remain visible in the row-disposition audit and are not discarded.

For the preliminary source-file profile, the exact-key comparison used the source date, source pack/variety value (case and spacing normalised only), grade (case and spacing normalised only), and quantity converted to quintals. No source-value aliases were silently merged. If the client later approves additional pack or grade mappings, the match process and counts must be rerun and the change recorded.

### Powder handling

Powder transactions will be shown as a separate category. Powder will **not** be compared with other lots or other grades in the like-for-like yard-price comparison. Any Powder-specific market comparison will remain out of scope unless the client separately approves a suitable reference rule.

## 6. Preliminary Source-Row Accounting

The following counts were profiled from the twelve supplied monthly CSV files (4,254 data rows in total). They are a preliminary design baseline and must be reproduced by the first-slice pipeline before acceptance. If approved category mappings or subsequent validation decisions change the result, update these counts and the decision log.

| Disposition / group | Count | Explanation |
|---|---:|---|
| Matched Patti–Sale pairs | 833 pairs | All 833 eligible Sale/Vikri rows were paired using the oldest-unmatched-Patti fallback; no exact-key matches were found under the preliminary source-value comparison. |
| Source rows participating in matched pairs | 1,666 rows | 833 Patti rows plus 833 Sale/Vikri rows. |
| Unmatched Patti rows | 349 rows | Eligible Patti rows remaining after the matching process. |
| Unmatched Sale/Vikri rows | 0 rows | No eligible Sale/Vikri rows remained unmatched in the preliminary profile. |
| Other valid source rows outside Patti-to-Sale matching | 2,175 rows | Aavak and Purchase records retained for their own processing and analysis; they are not Patti-to-Sale match candidates. |
| Excluded exact-duplicate rows | 51 rows | Repeated exact row copies beyond the first retained occurrence. |
| Excluded test/demo rows | 13 rows | Rows identified by test/demo party-name markers. There was no overlap with the exact-duplicate rows in this profile. |
| **Total source rows** | **4,254 rows** | **1,666 matched + 349 unmatched Patti + 0 unmatched Sale/Vikri + 2,175 other retained + 64 excluded.** |

The row-disposition audit will retain a status for every source row. The pipeline will produce monthly and overall counts so the sum reconciles exactly to each original file's row count. The preliminary counts above are not a substitute for the repeatable pipeline output.

## 7. Business Measures

Measures will be computed from validated records. Any measure dependent on an unresolved business rule will remain pending until the client confirms that rule.

1. **Auction price per quintal by pack and grade:** Compare each non-Powder lot with the Kolhapur yard price for the same day and applicable grade. The BRD specifies Grade No. 1 against the yard maximum, Grade No. 2 against the modal price, and Grade No. 3 against the minimum price. Powder is shown separately and is not compared with other lots.
2. **Commission earned:** Calculate by pack, grade, and month. Apply the client-confirmed default of **3% when the commission field is blank**. Preserve a nonblank written commission value and apply its interpretation according to the BRD/client-confirmed rule.
3. **Hamali earned:** Calculate by pack, grade, and month using the recorded per-box or per-quintal basis. Blank or unclear units remain flagged until confirmed.
4. **Payment delay:** Calculate the days between the date the farmer was paid and the date the trader paid the adat, by trader. Interpret `PAY_DATE` only according to the confirmed transaction-specific meaning.
5. **Trader outstanding:** Calculate the amount outstanding for each trader at each month-end, applying the BRD's oldest-dues-first rule.
6. **Early-payment interest cost:** Calculate at 11% per year on the amount paid to a farmer before the trader paid the adat. Document the day-count convention used.
7. **Arrivals by village and month:** Analyse arrivals by village and month where source data supports the measure.
8. **Trading margin:** Where an approved Patti-to-Sale relationship and calculation basis are available, calculate the difference between the corresponding sale value and purchase value. Do not use unapproved matches for reporting.
9. **Own-sale transactions:** Show the adat's own buy-and-sell transactions separately from normal commission transactions using the client's confirmed identification rule.

## 8. Data Validation and Quality Controls

Validation checks will run during every loading process. A failed mandatory check will stop the run with a clear error message.

- **Schema and column checks:** Confirm expected columns are present and values have valid types.
- **Date checks:** Parse supported date formats into a standard date; flag invalid or ambiguous dates rather than guessing.
- **Required values:** Identify missing values in required fields and record affected row counts.
- **Quantity and unit checks:** Validate numeric quantities and units. Convert quantities to quintals using the BRD rules: 1 quintal = 100 kg; one box or rawa = 30 kg.
- **Rate checks:** Apply the BRD rule: a rate below 200 is per kg; otherwise it is per quintal. Convert to rupees per quintal before comparison.
- **Commission checks:** Where the commission field is blank, apply 3% as confirmed by the client and log this default. Preserve nonblank source values for the approved interpretation rule.
- **Hamali checks:** Preserve source values and apply only the confirmed per-box or per-quintal basis. Flag blank or unclear cases.
- **Duplicate checks:** Identify exact duplicate rows and set aside duplicate copies with counts and reasons. Repeated transaction numbers with differing details are flagged for review, not automatically deleted.
- **Test-row checks:** Identify and set aside test/demo rows, recording the row and reason.
- **Category checks:** Validate transaction type, pack, grade, party, and market values against approved mappings. Flag unmapped values rather than silently merging them.
- **Market-data checks:** Verify positive prices and minimum ≤ modal ≤ maximum; record missing days and market-name mappings.
- **Matching checks:** Confirm that exact matches use the four agreed fields, FIFO fallback uses the oldest unmatched Patti, and no Patti is reused.
- **Row reconciliation:** Reconcile every source file's original row count to matched, unmatched, other retained, and excluded row dispositions.
- **Privacy checks:** Ensure farmer names and mobile numbers do not appear in dashboards, reports, logs, screenshots, or the repository. Use farmer codes in analytical outputs.

A separate data quality note will list each issue, its handling, and the number of affected rows.

## 9. Dashboard and Reports

The Streamlit dashboard is intended for the partners' end-of-auction-day review and will show:

- Auction price against the applicable Kolhapur yard reference price for eligible non-Powder lots.
- Powder transactions separately, without comparison to other lots.
- Commission and Hamali by pack, grade, and month.
- Payment timing, trader-wise outstanding, and early-payment interest cost.
- Arrivals by village and month where data supports the measure.
- Public market prices and arrivals, including recorded gaps.
- Data quality indicators and row-reconciliation summaries.

Release 1.0 also includes a findings report of no more than six pages, with every finding traceable to a table, and a separate data quality note. The existing Daily Auction Register is a reference format; any additional digital/exportable version will be confirmed with the client. The dashboard should open in under five seconds on an ordinary laptop and remain usable on a phone screen.

## 10. Technology, Reproducibility, and Testing

The implementation will use Python 3.11 or later, DuckDB over Parquet, Polars or pandas, Pandera or Great Expectations, Streamlit, Docker, and GitHub Actions.

The repository will provide one documented command to rebuild outputs from unchanged client source files and public data downloads. Automated tests will run on pull requests, including tests for validation rules and business measures. A decision log will record design and business-rule decisions. All changes will be submitted through reviewed pull requests.

Testing will include:

1. Load a representative first data slice and one month of public prices.
2. Verify source row counts and row-disposition reconciliation.
3. Verify the four-field Patti-to-Sale exact-match rule and oldest-unmatched-Patti fallback.
4. Manually verify commission for one auction day, including the blank-field 3% default.
5. Verify trader outstanding at one month-end using oldest dues first.
6. Test validation rules and business measures.
7. Rebuild on a clean machine and verify consistent outputs.
8. Confirm that farmer names and mobile numbers do not appear outside protected raw data.
9. Conduct the client walkthrough against BRD acceptance requirements.

## 11. Decision Log

| Date | Decision | Source / implementation note |
|---|---|---|
| 26 Dec 2026 | Match Patti to Sale using same date, pack, grade, and quantity; when no exact match exists, use the oldest unmatched Patti. | Client instruction from Snehal Kulkarni. Record exact-key or FIFO-fallback method on each pair. |
| 26 Dec 2026 | Apply 3% commission when the commission field is blank. | Client instruction from Snehal Kulkarni. Apply to blank commission fields and retain this rule in the processing log. |
| 26 Dec 2026 | Show Powder separately and do not compare Powder with other lots. | Client instruction from Snehal Kulkarni. Exclude Powder from the like-for-like grade comparison. |
| 26 Dec 2026 | Report matched, unmatched, and excluded source-row counts, with all source rows accounted for. | Client instruction from Snehal Kulkarni. Reproduce preliminary counts in the first-slice pipeline and reconcile to source totals. |

## 12. Open Clarifications and Dependencies

The following matters remain open and must not be guessed:

- Interpretation of nonblank numeric commission entries where the format is ambiguous.
- Hamali charge basis for unclear entries and blank Hamali handling.
- Meaning of `PAY_DATE` for each transaction type and treatment of missing payment dates.
- Approved mappings for variety, pack, and grade aliases.
- Identification and linking of own-sale transactions.
- Handling of missing party codes.
- Meaning and intended use of `MARKET` values.
- Whether `AMOUNT` is authoritative or should be recalculated from quantity and rate, and how discrepancies are resolved.
- Handling of repeated transaction numbers with differing details.
- Whether the Daily Auction Register needs a separate digital/exportable output.

Client responses will be recorded in the decision log and incorporated where they affect the design.

## 13. Project Risks and Mitigation

### 13.1 Missing or Invalid Data
**Risk:** Missing dates, party codes, or transaction values may affect analysis.  
**Mitigation:** Identify affected records, document the issue, and reconcile all source rows before accepting the data.

### 13.2 Duplicate and Conflicting Transactions
**Risk:** Duplicate or conflicting records may cause inaccurate calculations.  
**Mitigation:** Exclude exact duplicate copies with reasons and flag conflicting transaction numbers for review.

### 13.3 Unconfirmed Business Rules
**Risk:** Unconfirmed Hamali, payment-date, category, and amount rules may lead to incorrect measures.  
**Mitigation:** Keep affected calculations flagged until client clarification is received; do not silently assume a rule.

### 13.4 Public Market Data Gaps
**Risk:** Missing market dates or inconsistent market names may affect price comparisons.  
**Mitigation:** Record source details, market mappings, and missing days. Document any supplementary source used.

### 13.5 Data Privacy
**Risk:** Farmer names or mobile numbers could be exposed through reports, logs, or repository files.  
**Mitigation:** Keep raw files protected and use farmer codes in all analytical outputs.

### 13.6 Calculation and Matching Errors
**Risk:** Incorrect unit conversions, matching, or formulas may affect commission, outstanding, interest, and price analysis.  
**Mitigation:** Apply documented rules, preserve match lineage, automate checks, and manually verify representative calculations.

### 13.7 Client Approval Delays
**Risk:** Delayed approval may affect the development schedule.  
**Mitigation:** Submit the revised design promptly and restrict development to the first data slice until written approval or written permission to proceed is received.

## 14. Client Review and Approval

**Approval Status:** Approved for first data slice only.

**Client Feedback Date:** 26 December 2026.

**Approval Basis:** The client approved the revised design summary covering Patti–Sale matching, blank commission default of 3%, separate Powder reporting, and source row accounting.

**Review Limitation:** The client reviewed the summary and repository link, but has not independently confirmed the full document contents.

**Approved Scope:** Development of the first data slice only.

**Next Review:** Submit the first-slice output to the client for review.

**Build Restriction:** No development beyond the first data slice will proceed until the client reviews its output and provides further written approval.
