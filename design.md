# HarvestIQ Phase 1 – Design Document

**Client:** Panchganga Gul Adat, Kolhapur  
**Project:** HarvestIQ – Jaggery Auction and Commission Analytics  
**Release:** 1.0  
**Status:** Draft for client review  
**Prepared by:** HarvestIQ Project Team  

---

## 1. Purpose and Scope

This document describes the proposed data flow, database tables, business measures, data validation controls, public market data integration, dashboard, testing approach and project risks for HarvestIQ Phase 1.

The release covers twelve monthly Patti and Sale files from December 2025 to November 2026, together with daily public jaggery (gur) market prices and arrivals for Kolhapur APMC.

The objective is to provide reliable auction price comparisons, commission analysis, payment delay tracking and trader outstanding analysis.

Forecasting is outside the scope of Release 1.0.

No unresolved business rule will be silently assumed.

## 2. Data Flow

**Input Files:**

- Twelve monthly Patti and Sale CSV files provided by the client.
- Public daily Agmarknet market prices and arrivals for jaggery at Kolhapur APMC.

**Cleaning Steps:**

- Preserve original source files without manual modification.
- Load all records and maintain source-file and row-level tracking.
- Standardise column names, dates and transaction types.
- Convert quantities into quintals and rates into rupees per quintal using BRD rules.
- Validate required fields, data types, duplicates and test records.
- Document corrections and set aside invalid or unresolved records with reasons.

**Output Tables:**

- Clean Aavak and Vikri transaction tables.
- Farmer and trader dimension tables.
- Pack, grade and calendar dimension tables.
- Daily public market price and arrivals table.
- Patti-to-Sale matching table.
- Business measure tables for dashboard and reports.
- Row accounting and validation results.

## 3. Data Sources and Handling

### 3.1 Client Transaction Files

The twelve monthly Patti and Sale files received from the client will be used as the primary transaction data.

The following approach will be followed:

- Load all twelve monthly files as received.
- Do not edit or re-save original files manually.
- Keep raw client files outside version control.
- Record source filename, reporting month, ingestion date and original row count.
- Maintain source row references throughout processing.
- Document every correction applied during cleaning.

### 3.2 Row Accounting

Every source row will be assigned to exactly one of the following categories:

1. **Loaded as received:** Valid records loaded without correction.
2. **Loaded with correction:** Records loaded after a documented and approved correction.
3. **Set aside:** Duplicate, test, invalid or unresolved records excluded from business analysis with a documented reason.

A row-disposition audit table will maintain:

- Source filename.
- Source row number.
- Transaction reference, where available.
- Processing status.
- Correction applied, if any.
- Reason for setting aside, if applicable.

Monthly and overall reconciliation will follow this rule:

**Total source rows = Loaded as received + Loaded with correction + Set aside**

Every monthly source-file count must reconcile before the data is accepted.

### 3.3 Public Market Data

Public market data will come from Agmarknet, the Government of India's agricultural market information network.

Planned sources:

- Agmarknet official portal for wholesale prices and arrivals.
- CEDA Agri Market Data for historical Agmarknet data.
- Open Government Data platform (data.gov.in) for cross-checking and gap verification.

Required information:

- Daily minimum, maximum and modal prices.
- Daily arrivals.
- Commodity: Gur (Jaggery).
- Market: Kolhapur APMC.
- Project period: December 2025 to November 2026.

One main source will be selected for the historical period. Other sources will be used only for verification or documented gap filling.

For every downloaded dataset, the team will record:

- Source name and download location.
- Download date.
- Retrieval method.
- Market-name mapping.
- Missing trading days.
- Any documented supplementary source used.

Public data will remain unchanged after downloading. Missing market prices will not be silently filled.

All transaction prices will be converted to rupees per quintal before comparison with public prices.

## 4. Proposed Database Tables

DuckDB will be used for analytical storage and SQL transformations. Parquet will be used for persisted analytical datasets.

| Table | How it is built and purpose |
|---|---|
| `raw_transactions` | Loaded directly from the twelve monthly Patti and Sale files, retaining source-file and row references. |
| `row_disposition` | Created during processing to record whether every source row was loaded, corrected or set aside, including reasons. |
| `clean_aavak` | Built from validated farmer-side arrival, purchase and Patti records using approved transaction mappings. |
| `clean_vikri` | Built from validated trader-side Sale records using approved transaction mappings. |
| `dim_farmers` | Built using farmer codes for analytical identification. Names and mobile numbers are excluded from outputs. |
| `dim_traders` | Built using trader identifiers and codes for trader-level payment and outstanding analysis. |
| `dim_packs` | Stores standard pack categories and approved mappings from original variety and pack values. |
| `dim_grades` | Stores standard colour-grade categories and approved source-value mappings. |
| `dim_calendar` | Stores date attributes for daily, monthly and yearly analysis. |
| `fact_market_daily` | Built from public market data containing daily minimum, maximum, modal prices and arrivals. |
| `bridge_patti_sale` | Maintains approved links between farmer Patti and trader Sale records, including matching references and status. |
| `measure_commission_hamali` | Stores reusable commission and Hamali measures by pack, grade and month. |
| `measure_payments_outstanding` | Stores payment timing, trader outstanding and early-payment interest measures. |
| `validation_results` | Records validation checks, failures, affected row counts and processing results. |

Tables will be created through documented Python loading steps and SQL transformations in DuckDB.

Relationships, keys and exact column definitions will be finalised after source-file profiling and client clarification.

Each business measure will be defined once and reused by the dashboard and reports.

## 5. Business Measures

The following measures are planned according to the BRD.

### 5.1 Auction Price Comparison

Compare auction prices with the Kolhapur yard price for the same day and applicable colour grade.

The BRD specifies:

- Grade No. 1: Compare with yard maximum price.
- Grade No. 2: Compare with yard modal price.
- Grade No. 3: Compare with yard minimum price.

The reference price for Powder requires client confirmation.

### 5.2 Commission Earned

Calculate commission earned by pack, grade and month.

The BRD rule is 3% of auction value unless a different commission is written.

Blank commission values and numeric commission interpretations require client confirmation.

### 5.3 Hamali Earned

Calculate Hamali charges by pack, grade and month.

The BRD specifies Hamali per box or per quintal as written.

Unclear units and blank Hamali values will remain flagged until clarification is received.

### 5.4 Payment Delay

Measure the number of days between the date the farmer was paid and the date the trader paid the adat.

The measure will be analysed by trader.

The meaning of PAY_DATE for different transaction types must be confirmed.

### 5.5 Trader Outstanding

Calculate the amount outstanding from each trader at every month-end.

The BRD's oldest-dues-first rule will be applied.

### 5.6 Early-Payment Interest Cost

Calculate interest on the amount paid to the farmer before the trader paid the adat.

The BRD specifies an annual interest rate of 11%.

The day-count convention and payment-date handling will be documented.

### 5.7 Arrivals by Village and Month

Analyse quantities arriving from different villages by month, subject to the availability and quality of village information.

### 5.8 Trading Margin

Where a valid purchase-to-sale relationship can be established, calculate the difference between sale value and corresponding purchase value.

The calculation basis will be finalised using the approved transaction-matching rule.

### 5.9 Own-Sale Transactions

Identify and report the adat's own buy-and-sell transactions separately from normal commission transactions using the client's confirmed identification rule.

## 6. Data Validation and Quality Controls

Validation checks will run during every data-loading process.

A failed mandatory check will stop the run with a clear error message.

### 6.1 Schema and Column Checks

Verify expected columns, data types and required fields.

### 6.2 Date Checks

Standardise supported date formats and identify invalid or ambiguous dates without guessing.

### 6.3 Missing Value Checks

Identify blank or missing values in required fields and record affected row counts.

### 6.4 Quantity and Unit Checks

- Validate numeric quantities.
- Convert all quantities into quintals.
- Apply the BRD conversion rules.
- 1 quintal = 100 kg.
- One box or rawa = 30 kg.

### 6.5 Rate Checks

Apply the BRD rate rule:

- Rate below 200: per kg.
- Rate of 200 or above: per quintal.

Convert rates to rupees per quintal before comparison.

### 6.6 Commission and Hamali Checks

Preserve original values and apply only approved interpretation and calculation rules.

Unresolved values will remain flagged.

### 6.7 Duplicate Checks

Identify exact duplicate records and set them aside with reasons.

Records with repeated transaction numbers but different details will be flagged for review rather than automatically deleted.

### 6.8 Test Record Checks

Identify test records, exclude them from business analysis and maintain a record of why they were excluded.

### 6.9 Category Checks

Validate transaction types, packs, grades, party codes and market values against approved mappings.

Unmapped values will be flagged instead of silently merged.

### 6.10 Public Market Data Checks

- Verify that prices are positive.
- Check minimum ≤ modal ≤ maximum.
- Identify missing trading days.
- Record market-name mappings and source differences.

### 6.11 Row Reconciliation

Reconcile every monthly source file against loaded, corrected and set-aside records.

### 6.12 Privacy Checks

Farmer names and mobile numbers must not appear in dashboards, reports, logs, screenshots or the repository.

Analytical outputs will identify farmers only by code.

A separate data quality note will document all identified issues, handling methods and affected row counts.

## 7. Dashboard and Reports

The project will use Streamlit to develop an interactive dashboard for the business partners.

The dashboard will display:

- Auction prices against applicable Kolhapur yard reference prices.
- Commission and Hamali earned by pack, grade and month.
- Payment timing and trader-wise outstanding amounts.
- Early-payment interest cost.
- Arrivals by village and month, where data supports the measure.
- Daily public market prices and arrivals.
- Data quality indicators and row reconciliation results.

Additional deliverables:

1. Findings report of no more than six pages, with each finding traceable to a table.
2. Separate data quality note.
3. Dashboard with the required business measures.

The existing Daily Auction Register will be used as a reference format. Any additional digital or exportable version will be confirmed with the client.

The dashboard should open in under five seconds on an ordinary laptop and remain usable on a phone screen.

## 8. Technology and Reproducibility

The project will use the following technology stack:

- Python 3.11 or later.
- DuckDB over Parquet.
- Polars or pandas.
- Pandera or Great Expectations.
- Streamlit.
- Docker.
- GitHub Actions.

The project will maintain a reproducible pipeline.

A documented command will rebuild analytical outputs from unchanged client source files and public market data downloads.

Automated tests will run on pull requests, including checks for validation rules and business measures.

All changes will be submitted through reviewed pull requests.

A decision log will record technical decisions and approved business rules.

## 9. Testing and Acceptance Approach

Testing will include:

1. Load a representative first data slice using sample transaction records and one month of public prices.
2. Verify source row counts and reconciliation.
3. Confirm every source row is loaded, corrected with a reason or set aside with a reason.
4. Manually verify commission calculations for one auction day.
5. Verify trader outstanding at one month-end using the oldest-dues-first rule.
6. Test validation rules and business measures.
7. Rebuild the project on a clean machine and verify consistent results.
8. Check that farmer names and phone numbers do not appear outside protected raw data.
9. Conduct the client walkthrough against BRD acceptance requirements.

## 10. Open Clarifications and Dependencies

The following matters require client clarification before the affected calculations or mappings are finalised:

- Blank commission handling and interpretation of commission values.
- Patti and Sale transaction matching rules.
- Public market-price reference for Powder.
- Hamali charge basis and blank-value handling.
- Meaning of PAY_DATE for different transaction types.
- Variety and grade mappings.
- Own-sale identification and reporting.
- Missing party-code handling.
- Meaning of MARKET values.
- AMOUNT calculation and discrepancy handling.
- Repeated transaction numbers with conflicting details.
- Additional Daily Auction Register output requirements.

All client responses will be recorded in the decision log and reflected in the design document where applicable.

## 11. Project Risks and Mitigation

### 11.1 Missing or Invalid Data

**Risk:** Missing dates, party codes or transaction values may affect analysis.

**Mitigation:** Identify affected records, document the issue and reconcile all source rows before accepting the data.

### 11.2 Duplicate and Conflicting Transactions

**Risk:** Duplicate or conflicting transaction records may cause inaccurate calculations.

**Mitigation:** Identify exact duplicates separately and flag conflicting records for review before exclusion or correction.

### 11.3 Unconfirmed Business Rules

**Risk:** Unconfirmed commission, Hamali, matching and market-price rules may lead to incorrect measures.

**Mitigation:** Do not assume unresolved rules. Keep affected calculations pending until client clarification is received.

### 11.4 Public Market Data Gaps

**Risk:** Missing market dates or inconsistent market names may affect price comparisons.

**Mitigation:** Record source details, market mappings and missing days. Document any supplementary source used.

### 11.5 Data Privacy

**Risk:** Farmer names or mobile numbers could be exposed through reports, logs or repository files.

**Mitigation:** Keep raw files protected and use farmer codes in all analytical outputs.

### 11.6 Calculation Errors

**Risk:** Incorrect unit conversions or calculation logic may affect commission, outstanding and interest results.

**Mitigation:** Implement automated validation and manually verify representative calculations.

### 11.7 Client Approval Delays

**Risk:** Delayed approval may affect the development schedule.

**Mitigation:** Submit the design promptly, document pending decisions and restrict development to the first data slice until written approval is received.

## 12. Client Review and Approval

**Approval Status:** Pending.

**Document Status:** Prepared for client review.

**Submission Date:** To be recorded after successful submission.

The design document will be shared with the client together with a repository link and a short summary.

Any requested changes will be documented and incorporated into the design.

No build work beyond the first data slice will proceed until written client approval or written permission to proceed is received.
