{{ config(materialized='view') }}

select
    upper(trim(ticker)) as ticker,
    `end` as period_end_date,
    cast(revenue as int64) as revenue_usd,
    cast(net_income as int64) as net_income_usd,
    cast(operating_income as float64) as operating_income_usd,
    cast(operating_cash_flow as float64) as operating_cash_flow_usd,
    cast(capex as float64) as capex_usd
from {{ source('edgar_raw', 'company_quarterly') }}
where ticker is not null
  and `end` is not null