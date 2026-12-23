markdown
# EDGAR Financial Platform

Quarterly financials for five enterprise software companies, built as an
end-to-end analytics engineering pipeline:

SEC EDGAR company facts -> Python extraction -> BigQuery raw layer
-> dbt staging and marts -> Power BI dashboard

Companies: Oracle (ORCL, anchor), Microsoft (MSFT), Salesforce (CRM),
IBM (IBM), and Adobe (ADBE). SAP is excluded because IFRS 20-F reporting
would reduce comparability.

## Dashboard

### Company comparison — latest quarter

Margin trends
Oracle deep dive — revenue vs capex
Grain
One row per company per fiscal quarter: 177 company-quarters from 2018
onward in fct_financials_quarterly. Fiscal calendars differ (Oracle
ends May 31, Microsoft June 30, Salesforce January 31, Adobe late
November, IBM December 31), so companies are aligned by
period_end_date, never by fiscal quarter label.

Modeling decisions
Revenue concept differs by filer and changed with ASC 606 in 2018.
The extractor combines revenue concepts across the transition and
scopes the dataset from 2018 for comparability. It checks recency,
not just existence: Microsoft still carries a Revenues series that
ends in 2010.
EDGAR reports income statement and cash flow items cumulatively
within each fiscal year (Q1, H1, 9M, FY). Standalone quarters are
derived by differencing consecutive cumulative values within each
fiscal year. This recovers Q4, which filers report only inside the
annual 10-K total, and keeps TTM and YoY calculations on four
consecutive quarters.
Comparative duplicates are deduplicated by fiscal year start and
period end, keeping the most recently filed value.
IBM does not report OperatingIncomeLoss. Its operating income and
operating margin stay null instead of being imputed.
Margins, free cash flow, revenue growth, and TTM metrics are
calculated in dbt, not in Python, so the definitions live in one
tested place. TTM metrics are null until four quarters exist.
dbt models
stg_company_quarterly (view): renames and casts the raw table.
dim_company (table): one row per company, with CIK and fiscal year end.
fct_financials_quarterly (table): quarterly measures plus net,
operating, and FCF margins, revenue growth YoY, and TTM revenue,
net income, and net margin.
Eight data tests cover keys, accepted tickers, relationships, and
not-null measures. dbt build passes 11 of 11 (3 models, 8 tests).

Findings
Latest reported quarter per company, verified December 22, 2026.
Period ends differ because fiscal calendars differ.

Ticker	Period end	Revenue ($B)	Revenue TTM ($B)	Net margin	Operating margin	FCF margin
MSFT	2026-09-30	92.28	346.45	39.7%	49.8%	20.2%
ADBE	2026-08-28	6.76	25.97	27.0%	34.8%	36.1%
ORCL	2026-11-30	22.09	77.81	22.4%	33.6%	-110.5%
CRM	2026-10-31	11.63	45.31	17.5%	22.8%	12.6%
IBM	2026-09-30	17.10	69.87	12.8%	n/a	21.6%
Oracle's FCF margin of -110.5% means AI data center capex ran at more
than twice quarterly revenue: $30.83B of capex against $22.09B of
revenue in the quarter. Adobe converts revenue to free cash flow best
in the group; Microsoft has the strongest margins overall.

Repository structure
src/extract_edgar.py - SEC EDGAR extraction in Python.
notebooks/edgar_extraction.ipynb - exploratory extraction notebook.
data/all_companies_quarterly.csv - extracted quarterly data, 177 rows.
dbt/ - dbt project: staging, marts, schema documentation, tests.
powerbi/edgar_dashboard.pbix - Power BI dashboard, 3 pages.
images/ - dashboard screenshots.