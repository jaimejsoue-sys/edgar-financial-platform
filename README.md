# EDGAR Financial Platform

End-to-end analytics engineering pipeline: SEC EDGAR -> Python -> BigQuery -> dbt -> Power BI.

Quarterly financials for five enterprise software companies: Oracle (anchor), Microsoft, Salesforce, IBM, and Adobe.

## What it does

- Extracts XBRL company facts from the SEC EDGAR API for each company (by CIK).
- Builds one row per company-quarter with revenue, net income, operating income,
  operating cash flow, and capex.
- Derives net margin, operating margin, free cash flow, and FCF margin.

## Modeling decisions

- **Grain:** one row per company per fiscal quarter, keyed by period end date.
- **Revenue concept differs by company:** Oracle, Microsoft, and Salesforce report
  `RevenueFromContractWithCustomerExcludingAssessedTax`; IBM and Adobe report `Revenues`.
  The extractor tries candidates in order and requires recent data, so it never
  picks a dead concept (Microsoft's `Revenues` ends in 2010).
- **Comparative duplicates:** each filing repeats prior-year quarters. Records are
  deduplicated by period end, keeping the most recently filed value.
- **Year-to-date vs quarter:** cash flow is reported cumulatively (90/180/270/365 days).
  Quarterly values are derived by differencing cumulative amounts within each fiscal
  year. The same derivation recovers Q4, which is never reported standalone.
- **Fiscal calendars differ:** Oracle ends May 31, Microsoft June 30, Salesforce
  January 31, Adobe late November, IBM December 31. Comparisons align by period
  end date, never by fiscal quarter label alone.
- **Missing concepts stay missing:** IBM does not report `OperatingIncomeLoss`;
  the column is left null instead of imputed.

## Early findings

- Microsoft net margin 39.7% vs Oracle 22.4% (latest reported quarter).
- Oracle FCF margin -110% in its latest quarter: AI data center capex is
  running at more than twice quarterly revenue.
- Adobe has the strongest FCF margin of the five at 36%.
