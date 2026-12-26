# HarvestIQ Phase 1 – Design Document

**Client:** Panchganga Gul Adat, Kolhapur  
**Project:** HarvestIQ – Jaggery Auction and Commission Analytics  
**Release:** 1.0  
**Status:** Draft for client review  

---

## 1. Purpose and scope

This document describes the proposed data flow, storage tables, business measures, validation controls, dashboard, and rebuild process for HarvestIQ Phase 1.

The release covers the client's twelve monthly Patti and Sale exports for **December 2025 to November 2026**, together with daily public jaggery (gur) market prices and arrivals for **Kolhapur APMC** over the same period. Forecasting is outside Release 1.0.

The design will be updated when the client answers the open clarification questions. No unresolved business rule will be silently assumed.

## 2. Data flow

**Input files:** The twelve monthly Patti and Sale CSV exports received from the client, plus public daily Agmarknet prices and arrivals for gur at Kolhapur APMC.

**Cleaning steps:** Preserve source files unchanged; load and account for every row; standardise dates and transaction labels; convert quantities to quintals and rates to rupees per quintal using the BRD rules; validate every column; document corrections; and set aside exact duplicates, test rows, and invalid or unresolved records with reasons.

**Output tables:** Clean Aavak and Vikri transaction tables; farmer and trader code dimensions; pack, grade, and calendar dimensions; daily public market price and arrivals; documented Patti-to-Sale links; and reusable business-measure views/tables for the dashboard and reports.

## 3. Data sources and handling

### 3.1 Client transaction files

- Load all twelve monthly files as received. Do not edit or re-save raw files manually.
- Keep raw files outside version control. The repository must not contain raw client files or personal data.
- Record the source filename, month, ingestion time, source row count, and processing result for each file.
- Every source row must be accounted for as loaded, loaded with a documented correction, or set aside with a documented reason. Monthly counts must reconcile to the source files.

### 3.2 Public market data

- Use Agmarknet public daily wholesale prices and arrivals for gur at Kolhapur APMC for the project period.
- Record the source used, download date, retrieval steps, market-name mapping, and missing days.
- Keep public source downloads unchanged. Do not edit public data by hand or silently fill missing days.
- Public prices are published per quintal. Convert the client's transaction values to the same unit before comparison.
- Validate public prices: values must be positive and minimum price must not exceed modal price, which must not exceed maximum price.

## 4. Proposed database tables

DuckDB will be used for analytical storage and SQL transformations. Parquet will be used for persisted analytical datasets where appropriate.

| Table | Purpose |
|---|---|
| `raw_transactions` | Source records loaded as received, with source-file and row lineage. Raw personal data remains protected and is not exposed in outputs. |
| `clean_aavak` | Validated farmer-side arrival/purchase/Patti records, using the agreed transaction mapping. |
| `clean_vikri` | Validated trader-side sale records, using the agreed transaction mapping. |
| `dim_farmers` | Farmer codes only for analytical outputs; no names or mobile numbers. |
| `dim_traders` | Trader identifiers/codes used for trader-level analysis. |
| `dim_packs` | Standard pack categories and approved source-value mappings. |
| `dim_grades` | Standard grade categories and approved source-value mappings. |
| `dim_calendar` | Date attributes used for daily, monthly, and year-period analysis. |
| `fact_market_daily` | Daily public minimum, maximum, and modal prices and arrivals for the market, commodity, and variety/grade reference used. |
| `bridge_patti_sale` | Approved links between farmer Patti-side and trader Sale-side records, including match method and confidence/status where appropriate. |
| `measure_commission_hamali` | Reusable commission and Hamali measures by pack, grade, and month. |
| `measure_payments_outstanding` | Payment timing, month-end trader outstanding, and early-payment interest measures. |

Exact columns, keys, and relationships will be finalised after profiling the source files and receiving client clarification on the matching and category rules. Each business measure will be defined once in documented SQL and reused by reports and the dashboard.

## 5. Business measures

The following measures are planned from the BRD. Calculations that depend on unresolved client clarifications will remain pending until the relevant rule is confirmed.

1. **Auction price per quintal by pack and grade:** Compare each auction price with the Kolhapur yard reference price for the same day and applicable grade. The BRD specifies Grade No. 1 against the yard maximum, Grade No. 2 against the modal price, and Grade No. 3 against the minimum price. The reference for Powder is an open client clarification.
2. **Commission earned:** Calculate by pack, grade, and month. The BRD rule is 3% of auction value unless a different value is written. Handling of blank commission values and interpretation of numeric entries such as `2.5` require client confirmation.
3. **Hamali earned:** Calculate by pack, grade, and month using the charge basis recorded for the transaction. The BRD says Hamali is per box or per quintal as written; unclear units and blank values require client confirmation.
4. **Payment delay:** Calculate the days between paying the farmer and the trader paying the adat, by trader. The meaning of `PAY_DATE` for each transaction type and treatment of missing dates require confirmation.
5. **Trader outstanding:** Calculate the amount outstanding for each trader at each month-end, applying the BRD's oldest-dues-first rule.
6. **Early-payment interest cost:** Calculate at 11% per year on the amount from the date the farmer was paid to the date the trader paid. The implementation will document the day-count convention used.
7. **Arrivals by village and month:** Include as a Should-have measure, subject to the availability and quality of village information in the source data.
8. **Trading margin:** Where a valid purchase-to-sale relationship can be established, calculate the difference between the sale value and corresponding purchase value. The exact basis and applicability will be documented against the approved matching rule before this measure is used in client reporting.
9. **Own sales:** Show the adat's own buy-and-sell transactions separately from normal commission transactions, using the client's confirmed identification rule.

## 6. Data validation and quality controls

Validation checks will run on every loading run. A failed mandatory check will stop the run with a clear message.

- **Schema and column checks:** Confirm expected columns are present and values have valid types.
- **Date checks:** Parse supported source date formats into a standard date; flag invalid or ambiguous dates rather than guessing.
- **Required values:** Identify missing values in required fields and record the affected row count.
- **Quantity and unit checks:** Validate numeric quantities and units. Convert quantities to quintals using the BRD rules: 1 quintal = 100 kg; one box or rawa = 30 kg.
- **Rate checks:** Apply the BRD rule: a rate below 200 is per kg; otherwise it is per quintal. Convert to a common rupees-per-quintal basis before comparison.
- **Commission and Hamali checks:** Preserve original values and apply only approved parsing and calculation rules. Unresolved or blank cases remain flagged pending client clarification.
- **Duplicate checks:** Identify exact duplicate rows and set them aside with counts and reasons. Repeated transaction numbers with differing details must be flagged as conflicts for review, not automatically deleted.
- **Test-row checks:** Identify and set aside test rows, listing each row and the reason.
- **Category checks:** Validate pack, grade, transaction-type, party, and market values against approved mappings. Unmapped values are flagged rather than silently merged.
- **Public market checks:** Check positive prices and the minimum ≤ modal ≤ maximum relationship; record missing days for each market/variety reference.
- **Row reconciliation:** Reconcile every month's source-row count to loaded, corrected, and set-aside rows.
- **Privacy checks:** Farmer names and phone numbers must not appear in dashboards, reports, logs, screenshots, or the repository. Analytical outputs identify farmers only by code.

A data quality note will list every issue found, how it was handled, and how many rows it affected.

## 7. Dashboard and reports

The Streamlit dashboard is intended for the partners' end-of-auction-day review and will show:

- Auction price against the applicable Kolhapur yard reference price.
- Commission and Hamali earned by pack, grade, and month.
- Payment timing, trader-wise outstanding, and early-payment interest cost.
- Arrivals by village and month where the data supports the measure.
- Public market prices and arrivals, including recorded gaps.
- Data quality indicators and row reconciliation summaries.

Release 1.0 also includes:

- A findings report of no more than six pages, with every finding traceable to a table.
- A separate data quality note.
- The existing Daily Auction Register is a reference format. Whether an additional digital/exportable version is required will be confirmed with the client.

The dashboard should open in under five seconds on an ordinary laptop and remain usable on a phone screen, as required by the BRD.

## 8. Technology and reproducibility

The implementation will use the project-mandated stack:

- Python 3.11 or later.
- DuckDB over Parquet.
- Polars or pandas.
- Pandera or Great Expectations for data checks.
- Streamlit for the dashboard.
- Docker for a consistent runtime environment.
- GitHub Actions for automated checks.

The repository will provide one documented command to rebuild outputs from the unchanged client source files and public data downloads. Automated tests will run on pull requests, including tests for validation rules and business measures. Changes will be made through reviewed pull requests, and each team member will commit under their own account. A decision log will record design and business-rule decisions.

## 9. Testing and acceptance approach

Testing will include:

1. A first data slice using a limited representative input and one month of public prices.
2. Row-count reconciliation for every monthly source file.
3. Verification that every source row is loaded, corrected with a reason, or set aside with a reason.
4. Manual verification of commission for one auction day against the implemented calculation.
5. Manual verification of trader outstanding at one month-end using the oldest-dues-first rule.
6. Repeat rebuilds on a clean machine to confirm the same tables and reconciled row counts.
7. Checks that no farmer name or phone number appears outside protected raw data.
8. Client walkthrough and acceptance against the BRD scenarios.

## 10. Open clarifications and design dependencies

The following points require client confirmation before the affected rules are finalised:

- Blank commission handling and interpretation of commission values.
- The method for matching farmer Patti records to trader Sale records.
- The public market-price reference for Powder.
- Hamali charge basis and blank Hamali handling.
- The meaning of `PAY_DATE` by transaction type and treatment of missing dates.
- Approved mappings for additional variety and grade values.
- Identification and linking of own-sale transactions.
- Handling of missing party codes.
- Meaning and intended use of the `MARKET` field.
- Whether `AMOUNT` is authoritative or should be recalculated from quantity and rate, and how discrepancies are resolved.
- Handling of repeated transaction numbers with differing details.
- Whether the Daily Auction Register needs a separate digital/exportable output.

The answers will be recorded in the decision log and incorporated into this document where they affect design.

## 11. Client review and approval

**Approval status:** Pending.  
**Submitted to client:** Not yet successfully submitted.  
**Submission date:** To be recorded after successful delivery.  

This document must be sent to the client for written approval. Build work beyond the first data slice will remain paused until written approval or written permission to proceed is received. Any requested changes will be recorded and incorporated before the affected work proceeds.
