{{ config(materialized='table') }}

with companies as (
    select 'ORCL' as ticker, 'Oracle' as company_name,
           '0001341439' as cik, 'May 31' as fiscal_year_end
    union all
    select 'MSFT', 'Microsoft', '0000789019', 'June 30'
    union all
    select 'CRM', 'Salesforce', '0001108524', 'January 31'
    union all
    select 'IBM', 'International Business Machines', '0000051143', 'December 31'
    union all
    select 'ADBE', 'Adobe', '0000796343', 'Late November'
)

select * from companies