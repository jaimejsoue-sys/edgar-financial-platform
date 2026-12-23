"""Extract quarterly financials from SEC EDGAR company facts.

Income-statement and cash-flow concepts are reported cumulatively within
each fiscal year (Q1, H1, 9M, FY). Standalone quarters are derived by
differencing consecutive cumulative values, which also recovers Q4,
reported only inside the annual 10-K total.
"""

import time

import pandas as pd
import requests

HEADERS = {"User-Agent": "Jaime Silva jaimejsoue@gmail.com"}

COMPANIES = {
    "ORCL": {"cik": "0001341439", "fiscal_start_months": {6}},
    "MSFT": {"cik": "0000789019", "fiscal_start_months": {7}},
    "CRM": {"cik": "0001108524", "fiscal_start_months": {2}},
    "IBM": {"cik": "0000051143", "fiscal_start_months": {1}},
    "ADBE": {"cik": "0000796343", "fiscal_start_months": {11, 12}},
}

REVENUE_CONCEPTS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
]


def fetch_gaap(cik):
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.json()["facts"]["us-gaap"]


def cumulative_records(gaap, concept, fiscal_start_months):
    if concept not in gaap:
        return pd.DataFrame(columns=["start", "end", "val", "filed"])
    records = gaap[concept]["units"].get("USD", [])
    df = pd.DataFrame(records)
    if df.empty:
        return pd.DataFrame(columns=["start", "end", "val", "filed"])
    df["start"] = pd.to_datetime(df["start"])
    df["end"] = pd.to_datetime(df["end"])
    df["duration_days"] = (df["end"] - df["start"]).dt.days
    cumulative = (
        df["duration_days"].between(75, 110)
        | df["duration_days"].between(165, 200)
        | df["duration_days"].between(255, 295)
        | df["duration_days"].between(340, 385)
    )
    fiscal_start = df["start"].dt.month.isin(fiscal_start_months) & ((df["start"].dt.day <= 10) | (df["start"].dt.day >= 25))
    df = df[cumulative & fiscal_start].copy()
    df = df.sort_values("filed").drop_duplicates(["start", "end"], keep="last")
    return df[["start", "end", "val", "filed"]]


def derive_quarters(gaap, concept, fiscal_start_months):
    df = cumulative_records(gaap, concept, fiscal_start_months)
    if df.empty:
        return pd.Series(dtype="float64", name=concept)
    quarters = {}
    for _, group in df.groupby("start"):
        group = group.sort_values("end")
        previous_val = 0
        previous_end = None
        for _, row in group.iterrows():
            if previous_end is not None and not 75 <= (row["end"] - previous_end).days <= 110:
                previous_val = row["val"]
                previous_end = row["end"]
                continue
            quarters[row["end"]] = row["val"] - previous_val
            previous_val = row["val"]
            previous_end = row["end"]
    return pd.Series(quarters, name=concept).sort_index()


def revenue_concept(gaap, fiscal_start_months):
    for concept in REVENUE_CONCEPTS:
        series = derive_quarters(gaap, concept, fiscal_start_months)
        if not series.empty and series.index.max() >= pd.Timestamp("2025-01-01"):
            return concept
    raise ValueError("No current revenue concept found")


def revenue_series(gaap, fiscal_start_months):
    series = derive_quarters(gaap, REVENUE_CONCEPTS[0], fiscal_start_months)
    for concept in REVENUE_CONCEPTS[1:]:
        series = series.combine_first(derive_quarters(gaap, concept, fiscal_start_months))
    return series.sort_index()


def extract_company(ticker, config):
    gaap = fetch_gaap(config["cik"])
    months = config["fiscal_start_months"]
    series = {
        "revenue": revenue_series(gaap, months),
        "net_income": derive_quarters(gaap, "NetIncomeLoss", months),
        "operating_income": derive_quarters(gaap, "OperatingIncomeLoss", months),
        "operating_cash_flow": derive_quarters(
            gaap, "NetCashProvidedByUsedInOperatingActivities", months
        ),
        "capex": derive_quarters(
            gaap, "PaymentsToAcquirePropertyPlantAndEquipment", months
        ),
    }
    df = pd.concat(series.values(), axis=1, keys=series.keys())
    df = df.reset_index().rename(columns={"index": "end"})
    df["ticker"] = ticker
    return df


def main():
    frames = []
    for ticker, config in COMPANIES.items():
        frames.append(extract_company(ticker, config))
        time.sleep(0.2)
    df = pd.concat(frames, ignore_index=True)
    df = df[df["end"] >= "2018-01-01"].sort_values(["ticker", "end"])
    df["net_margin"] = df["net_income"] / df["revenue"]
    df["operating_margin"] = df["operating_income"] / df["revenue"]
    df["fcf"] = df["operating_cash_flow"] - df["capex"]
    df["fcf_margin"] = df["fcf"] / df["revenue"]
    columns = [
        "end", "revenue", "net_income", "operating_income",
        "operating_cash_flow", "capex", "ticker", "net_margin",
        "operating_margin", "fcf", "fcf_margin",
    ]
    df = df[columns]
    df.to_csv("data/all_companies_quarterly_v2.csv", index=False)
    print(df.groupby("ticker").size())
    print(df.groupby(["ticker", df["end"].dt.month]).size())
    print(df[df["ticker"] == "ORCL"].tail(8).to_string())


if __name__ == "__main__":
    main()