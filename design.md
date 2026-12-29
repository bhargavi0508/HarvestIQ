
# HarvestIQ Phase 1 - Design Document

## 1. Data flow

**Input files:** The 12 monthly Patti and Sale files provided by the client.

**Cleaning steps:** Validate all rows and columns, identify duplicates and test rows, document corrections, and set aside invalid records with clear reasons.

**Output tables:** Cleaned transaction tables, market price and arrivals tables, and analysis tables containing the agreed business measures.



## 2. Database Tables

The project will use DuckDB to store and analyse the processed data.

Planned tables:

1. **raw_transactions:** Original records loaded from the monthly Patti and Sale files.
2. **clean_transactions:** Validated and cleaned transaction records.
3. **market_data:** Daily market prices and arrivals collected from public market data sources.
4. **analysis_results:** Calculated business measures used by the dashboard and reports.

Exact columns and relationships will be finalised after reviewing the source files and confirming requirements with the client.



## 3. Business Measures

The system will calculate the following measures using validated transaction and market data:

1. **Price Comparison:** Compare the price paid and received with the corresponding market price on the same day.
2. **Trading Margin:** Calculate the difference between the selling price and purchase price.
3. **Payment Delay:** Measure the time taken to complete payments.
4. **Trader Outstanding:** Track the amount pending from traders.
5. **Market Comparison:** Compare transaction prices with daily market prices and arrivals.

All calculation formulas and business definitions will be confirmed with the client before implementation.



## 4. Data Validation Checks

The project will perform validation checks on every data loading run.

1. **Missing Values:** Identify missing or blank values in required fields.
2. **Duplicate Records:** Identify duplicate transactions and set them aside for review.
3. **Data Types:** Verify that dates, quantities, prices, and amounts have valid data types.
4. **Quantity Validation:** Check quantity values and maintain a consistent unit.
5. **Test Records:** Identify test records and exclude them from business analysis.
6. **Row Reconciliation:** Ensure every source row is accounted for as loaded, corrected, or set aside with a documented reason.
7. **Validation Report:** Record validation results and data quality issues for each run.

Validation rules will be finalised after reviewing the source files and confirming requirements with the client.



## 5. Dashboard and Reports

The project will use Streamlit to build an interactive dashboard.

The dashboard will display:

1. Monthly transaction summaries.
2. Price paid and received compared with market prices.
3. Trading margins.
4. Payment delays and trader outstanding amounts.
5. Market prices and arrivals.
6. Data quality and validation results.

The project will also generate a findings report of up to six pages and a separate data quality note.

Dashboard metrics and report formats will be confirmed with the client.




## 6. Testing and Rebuild Process

1. Test data loading using representative sample files before processing all 12 months.
2. Verify that validation checks run successfully.
3. Confirm that source row counts reconcile with loaded, corrected, and set-aside records.
4. Test business calculations against verified sample records.
5. Test dashboard tables, charts, and report outputs.
6. Use Docker to support a consistent project environment.
7. Use GitHub Actions to automate project checks.
8. Provide a documented command to rebuild the project from the source data.

No build work beyond the first data slice will proceed until the client approves the design or provides written approval.




## 7. Client Review and Approval

**Approval Status:** Pending

**Submitted to Client:** Not yet submitted

**Submission Date:** To be recorded after sending.

The design document will be shared with the client for review and approval.

Any changes requested by the client will be documented and incorporated into the design.

Development beyond the first data slice will remain paused until written client approval is received.


## 8. Team Responsibilities and Ownership

| Module | Owner |
|--------|-------|
| Loading | To be assigned |
| Validation | To be assigned |
| Market Data | To be assigned |
| Dashboard | To be assigned |

**Action Item:** During the next team meeting, please
assign one team member to each module and update the
Owner column with their name.