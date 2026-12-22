# EDGAR Financial Platform

Quarterly financials for five enterprise software companies, built as an
end-to-end analytics engineering pipeline:

SEC EDGAR company facts -> Python extraction -> BigQuery raw layer
-> dbt staging and marts -> Power BI (next)

Companies: Oracle (ORCL, anchor), Microsoft (MSFT), Salesforce (CRM),
IBM (IBM), and Adobe (ADBE). SAP is excluded because IFRS 20-F reporting
would reduce comparability.

## Grain

One row per company per fiscal quarter: 198 quarters in
`fct_financials_quarterly`. Fiscal calendars differ (Oracle ends May 31,
Microsoft June 30, Salesforce January 31, Adobe late November, IBM
December 31), so companies are aligned by `period_end_date`, never by
fiscal quarter label.

## Modeling decisions

- Revenue concept differs by filer. Oracle, Microsoft, and Salesforce use
  `RevenueFromContractWithCustomerExcludingAssessedTax`; IBM and Adobe
  use `Revenues`. The extractor checks recency, not just existence:
  Microsoft still carries a `Revenues` series that ends in 2010.
- EDGAR returns comparative duplicates and year-to-date accumulations.
  Income statement items are filtered to standalone quarters (80-100
  days) and deduplicated by period end, keeping the most recently filed.
- Cash flow items are reported cumulatively within the fiscal year, so
  standalone quarters are derived by differencing cumulative values
  within each fiscal year. This also recovers Q4, which filers do not
  report standalone.
- IBM does not report `OperatingIncomeLoss`. Its operating income and
  operating margin stay null instead of being imputed.
- Margins, free cash flow, revenue growth, and TTM metrics are calculated
  in dbt, not in Python, so the definitions live in one tested place.
  TTM metrics are null until four quarters exist.

## dbt models

- `stg_company_quarterly` (view): renames and casts the raw table.
- `dim_company` (table): one row per company, with CIK and fiscal year end.
- `fct_financials_quarterly` (table): quarterly measures plus net,
  operating, and FCF margins, revenue growth YoY, and TTM revenue,
  net income, and net margin.

Eight data tests cover keys, accepted tickers, relationships, and
not-null measures. `dbt build` passes 11 of 11 (3 models, 8 tests).

## Early findings

Latest reported quarter per company, verified December 22, 2026.
Period ends differ because fiscal calendars differ.

| Ticker | Period end | Revenue ($B) | Net margin | Operating margin | FCF margin |
|---|---|---:|---:|---:|---:|
| MSFT | 2026-09-30 | 92.28 | 39.7% | 49.8% | 20.2% |
| ADBE | 2026-08-28 | 6.76 | 27.0% | 34.8% | 36.1% |
| ORCL | 2026-11-30 | 22.09 | 22.4% | 33.6% | -110.5% |
| CRM | 2026-10-31 | 11.63 | 17.5% | 22.8% | 12.6% |
| IBM | 2026-09-30 | 17.10 | 12.8% | n/a | 21.6% |

Oracle's FCF margin of -110.5% means AI data center capex ran at more
than twice quarterly revenue. Adobe converts revenue to free cash flow
best in the group; Microsoft has the strongest margins overall.

## Repository structure

- `notebooks/edgar_extraction.ipynb` - SEC EDGAR extraction in Python.
- `data/all_companies_quarterly.csv` - extracted quarterly data, 198 rows.
- `dbt/` - dbt project: staging, marts, schema documentation, tests.

## How to run

1. Run the extraction notebook to rebuild the CSV from SEC EDGAR.
2. Load the CSV into BigQuery as `edgar_raw.company_quarterly`.
3. Configure a dbt profile named `edgar_dbt` for BigQuery with target
   dataset `edgar_analytics`. Credentials stay outside this repository.
4. From `dbt/`, run `dbt build`.
