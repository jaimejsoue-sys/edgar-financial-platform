{{ config(materialized='table') }}

with staged as (
    select * from {{ ref('stg_company_quarterly') }}
),

with_metrics as (
    select
        ticker,
        period_end_date,
        extract(year from period_end_date) as calendar_year,
        extract(quarter from period_end_date) as calendar_quarter,
        revenue_usd,
        net_income_usd,
        operating_income_usd,
        operating_cash_flow_usd,
        capex_usd,
        operating_cash_flow_usd - capex_usd as free_cash_flow_usd,
        safe_divide(net_income_usd, revenue_usd) as net_margin,
        safe_divide(operating_income_usd, revenue_usd) as operating_margin,
        safe_divide(
            operating_cash_flow_usd - capex_usd, revenue_usd
        ) as fcf_margin,
        lag(revenue_usd, 4) over w as revenue_prior_year_usd,
        sum(revenue_usd) over ttm as revenue_ttm_usd,
        sum(net_income_usd) over ttm as net_income_ttm_usd,
        count(*) over ttm as quarters_in_ttm
    from staged
    window
        w as (partition by ticker order by period_end_date),
        ttm as (
            partition by ticker
            order by period_end_date
            rows between 3 preceding and current row
        )
)

select
    ticker,
    period_end_date,
    calendar_year,
    calendar_quarter,
    revenue_usd,
    net_income_usd,
    operating_income_usd,
    operating_cash_flow_usd,
    capex_usd,
    free_cash_flow_usd,
    net_margin,
    operating_margin,
    fcf_margin,
    safe_divide(
        revenue_usd - revenue_prior_year_usd,
        revenue_prior_year_usd
    ) as revenue_growth_yoy,
    case when quarters_in_ttm = 4 then revenue_ttm_usd end
        as revenue_ttm_usd,
    case when quarters_in_ttm = 4 then net_income_ttm_usd end
        as net_income_ttm_usd,
    case
        when quarters_in_ttm = 4
        then safe_divide(net_income_ttm_usd, revenue_ttm_usd)
    end as net_margin_ttm
from with_metrics