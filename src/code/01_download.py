import requests, pandas as pd, io
from pathlib import Path
import sdmx
import os
import datetime
import zipfile

BASE_BIS = "https://stats.bis.org/api/v1"
IMF_DATA = sdmx.Client('IMF_DATA')
BASE_SNV = "https://data.snb.ch/api/cube"
BASE_JGB = "https://www.mof.go.jp/english/policy/jgbs/reference"
BASE_WEO = "https://www.imf.org/external/datamapper/api/v1"
BASE_WB = "https://api.worldbank.org/v2"
Parent = Path(__file__).parent.parent.parent

# API Calls
def bis_data(flow, key, start=None):
    params = {"format": "csv", "detail": "dataonly"}
    if start: params["startPeriod"] = start
    r = requests.get(f"{BASE_BIS}/data/BIS,{flow},1.0/{key}", params=params, timeout=120)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text))


def imf_data(dataset, key, start=None, end=None):
    params = {}
    if start: params["startPeriod"] = start
    if end: params["endPeriod"] = end
    data_msg = IMF_DATA.data(dataset, key=key, params=params)
    return sdmx.to_pandas(data_msg)  # Series with MultiIndex


def snb_data(cube, dim_sel=None, start=None, end=None, lang="en"):
    params = {}
    if dim_sel: params["dimSel"] = dim_sel
    if start: params["fromDate"] = start
    if end: params["toDate"] = end
    r = requests.get(f"{BASE_SNV}/{cube}/data/csv/{lang}", params=params, timeout=120)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text), sep=";", skiprows=3)  # skip header rows


def fred_data(series_id):
    """One FRED series (or a list of them) as a date-indexed DataFrame."""
    if isinstance(series_id, (list, tuple)):
        return pd.concat([fred_data(s) for s in series_id], axis=1, sort=True)
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                     params={"id": series_id}, timeout=120)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text), index_col=0, parse_dates=True,
                       na_values=".")



def jgb_data(dataset, datatype, name):
    """JGB data from the Japanese Ministry of Finance (static CSV file, no date filter).
    Row 0 is a title line ("Interest Rate ... (Unit : %)"), the column header is row 1."""
    r = requests.get(f"{BASE_JGB}/{dataset}/{datatype}/{name}.csv", timeout=120)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text), skiprows=1)


def weo_data(indicator):
    """IMF DataMapper (WEO): economies x years."""
    r = requests.get(f"{BASE_WEO}/{indicator}", timeout=120)
    r.raise_for_status()
    return pd.DataFrame(r.json()["values"][indicator]).T


def wb_data(indicator, source, date):
    """World Bank indicator for all economies, long format (iso3, year, value).
    Aggregates (regions, income groups) have an empty iso3 code."""
    r = requests.get(f"{BASE_WB}/country/all/indicator/{indicator}",
                     params={"source": source, "format": "json", "per_page": 20000, "date": date},
                     timeout=120)
    r.raise_for_status()
    rows = [(x["countryiso3code"], int(x["date"]), x["value"])
            for x in r.json()[1] if x["value"] is not None]
    return pd.DataFrame(rows, columns=["iso3", "year", "value"])


def excel_data(url):
    """An Excel file from a URL (first sheet)."""
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return pd.read_excel(io.BytesIO(r.content))


def csv_data(url):
    """A CSV file from a URL."""
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.content.decode("utf-8-sig")))


def comtrade_data(queries, pause=1.5, tries=5):
    """UN Comtrade public API (no key; at most 500 records per call), annual HS data.
    `queries`: list of parameter dicts (reporterCode, partnerCode, period, cmdCode, flowCode);
    calls are spaced and retried because the public endpoint rate-limits."""
    import time
    frames = []
    for q in queries:
        for attempt in range(tries):
            time.sleep(pause * (attempt + 1))
            r = requests.get("https://comtradeapi.un.org/public/v1/preview/C/A/HS", params=q, timeout=120)
            if r.ok and "data" in r.json():
                break
        else:
            raise RuntimeError(f"Comtrade query failed: {q}")
        d = r.json()
        assert d["count"] < 500, f"Comtrade preview limit reached, split the query: {q}"
        frames.append(pd.DataFrame(d["data"]))
    cols = ["period", "reporterCode", "partnerCode", "flowCode", "cmdCode", "primaryValue", "netWgt"]
    return pd.concat(frames, ignore_index=True)[cols]


def zip_csv_data(url, member):
    """One CSV file (`member`, path inside the archive) from a zip archive at a URL."""
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z, z.open(member) as f:
        return pd.read_csv(f)

# Euro predecessor ("legacy") currencies. The BIS keeps pre-1999 bonds in these
# currencies until they mature or are redenominated, so EUR alone understates the
# euro's share until ~2006. NLG (guilder) and XEU (ECU) are not in the BIS IDS data.
EUR_LEGACY = ["DEM", "FRF", "ITL", "ESP", "BEF", "ATS", "FIM", "IEP", "PTE", "LUF"]
# The Triennial Survey (1989-1998) also reports NLG and XEU (ECU).
EUR_LEGACY_TOV = EUR_LEGACY + ["NLG", "XEU"]

# BIS reference areas for exchange rates (WS_XRU is keyed by country, not currency):
# named COFER currencies EUR, JPY, GBP, CHF, CAD, AUD, CNY ...
COFER_FX_AREAS = ["XM", "JP", "GB", "CH", "CA", "AU", "CN"]
# ... and an assumed proxy basket for COFER "other currencies" (OTHC), whose
# composition the IMF does not publish: KRW, SGD, SEK, NOK, DKK, HKD, NZD.
OTHC_BASKET_AREAS = ["KR", "SG", "SE", "NO", "DK", "HK", "NZ"]

# R5: UN Comtrade years (2021 = before the sanctions on Russia) and importers whose bilateral
# imports are needed (M49 codes: China, India, Brazil, Russia, South Africa, Egypt, Ethiopia,
# Iran, United Arab Emirates, Indonesia)
COMTRADE_YEARS = [2021, 2024, 2025]
COMTRADE_IMPORTERS = [156, 699, 76, 643, 710, 818, 231, 364, 784, 360]

# Trade invoicing (Boz et al., 2025; ICPD 2.0, IMF), local file in inputs/ (no API). Read before
# the downloads because its country list defines the IMTS export weights below; tidied further down.
invoicing_raw = pd.read_excel(Parent / "inputs" / "trade_invoicing.xlsx", sheet_name="ICPD 2.0")
INVOICING_COUNTRIES = sorted(invoicing_raw["ISO3C"].unique())

# Main Data
# FX: only DEM is added. Summing all legacy currencies would double count trades
# between them (e.g. DEM/FRF), which disappeared with the euro.
# IR derivatives: single-currency contracts, so the legacy currencies can be summed.
data = {"fx": bis_data("WS_DER_OTC_TOV", "A.U.A.B.5J.A.5J.A.USD+EUR+CNY+CHF+JPY+DEM+TO1.TO1.A.A.3.C"),
        "ir": bis_data("WS_DER_OTC_TOV", f"A.U.A.D.5J.A.5J.A.USD+EUR+CNY+CHF+JPY+TO1+{'+'.join(EUR_LEGACY_TOV)}.TO1.A.A.3.C"),
        "deposits": bis_data("WS_LBS_D_PUB", "Q.S.C.G.USD+EUR+JPY+GBP+CHF+TO1.A.5J.A.5A.A.5J.N"),
        "debt": bis_data("WS_DEBT_SEC2_PUB", f"Q.3P.3P.1.1.C.A.A.USD+EUR+CNY+JPY+GBP+CHF+TO1+{'+'.join(EUR_LEGACY)}.A.A.A.A.A.I"),
        "reserves": imf_data("COFER", "G001.AFXRA..NV_USD.Q", start="1991-12-31", end="2026-12-30"),
        "exports": imf_data("IMTS", "USA+JPN+CHE+G163+CHN+GBR+SWE+NOR+KOR+G001+G998.XG_FOB_USD.G001.Q", start="1991-12-31", end="2026-12-30"),
        "exports_intra_EA": imf_data("IMTS", "G163.XG_FOB_USD.G163.Q", start="1991-12-31", end="2026-12-30"),
        "exports_intra_EU": imf_data("IMTS", "G998.XG_FOB_USD.G998.Q", start="1991-12-31", end="2026-12-30"),
        "imports": imf_data("IMTS", "USA+JPN+CHE+G163+CHN+GBR+SWE+NOR+KOR+G001+G998.MG_CIF_USD.G001.Q", start="1991-12-31", end="2026-12-30"),
        "imports_intra_EA": imf_data("IMTS", "G163.MG_CIF_USD.G163.Q", start="1991-12-31", end="2026-12-30"),
        "imports_intra_EU": imf_data("IMTS", "G998.MG_CIF_USD.G998.Q", start="1991-12-31", end="2026-12-30"),
        "fx_snb": snb_data("snbcurrc", dim_sel="D0(ICHF0,ICHF1,ICHF2,ICHF3,ICHF4,ICHF5,ICHF6)", start="1997-Q1", end="2026-Q4"),
        # BIS bilateral exchange rates, end of quarter (COLLECTION = E), units of currency per USD.
        # For the valuation adjustment of COFER reserves (04_valuation.py): the named COFER
        # currencies plus a proxy basket for "other currencies" (OTHC).
        "fx_rates": bis_data("WS_XRU", f"Q.{'+'.join(COFER_FX_AREAS + OTHC_BASKET_AREAS)}..E", start="1999-Q1"),
        # FRED Nominal Broad U.S. Dollar Index (daily). DTWEXBGS starts in 2006, so the
        # discontinued broad index DTWEXB (1995-2019) is spliced on for 2000-2005.
        "dxy": fred_data("DTWEXBGS"),
        "dxy_old": fred_data("DTWEXB"),
        # Safe-haven figure (08_safe_haven.py), daily:
        # FRED broad dollar index, CHF/USD, JPY/USD, VIX, US Treasury 10y and 2y
        # (DGS2 added on 24 Nov 2026 to the cached file for the same dates; see 08_safe_haven.py)
        "fred_safe_haven": fred_data(["DTWEXBGS", "DEXSZUS", "DEXJPUS", "VIXCLS", "DGS10", "DGS2"]),
        # R7 (16_event_study.py): St. Louis Fed Financial Stress Index, weekly (0 = average
        # stress since 1993), to compare the stress episodes (added on 15 Dec 2026)
        "fred_stress": fred_data("STLFSI4"),
        # SNB 10y yields: 10J0 = Swiss Confederation, 10J1 = German Bund. Without fromDate
        # the API returns only the latest month.
        "snb_yields": snb_data("rendoblid", dim_sel="D0(10J0,10J1)", start="1988-01-01"),
        # Japanese Ministry of Finance, JGB constant-maturity yields (1974 - end of last month)
        "jgb_yields": jgb_data("interest_rate", "historical", "jgbcme_all"),
        # Determinants table (09_determinants.py):
        # IMF WEO GDP (USD bn, market exchange rates) and general government gross debt (% GDP)
        "weo_NGDPD": weo_data("NGDPD"),
        "weo_GGXWDG_NGDP": weo_data("GGXWDG_NGDP"),
        # Chinn-Ito capital account openness index (2023 vintage)
        "kaopen": excel_data("https://web.pdx.edu/~ito/kaopen_2023.xls"),
        # World Bank WGI rule of law, estimate (source 3 = Worldwide Governance Indicators)
        "wgi_rl": wb_data("GOV_WGI_RL.EST", source=3, date="2015:2025"),
        # Overview heatmap (05_heatmap_overview.py): annual goods exports (FOB, USD) of all
        # economies in the invoicing data, used to weight the country invoicing shares.
        # Includes the euro area members; 05 drops them itself.
        "exports_invoicing_weights": imf_data("IMTS", "+".join(INVOICING_COUNTRIES) + ".XG_FOB_USD.G001.A",
                                              start="2000", end="2024"),
        # R3 (11_rmb_infra.py): annual goods exports (FOB) and imports (CIF) of all reporting
        # economies with China, the United States and the world (IMF IMTS, formerly DOTS)
        "trade_bilateral": imf_data("IMTS", ".XG_FOB_USD+MG_CIF_USD.CHN+USA+G001.A",
                                    start="2000", end="2024"),
        # R3: UN General Assembly ideal points (Bailey, Strezhnev & Voeten 2017; Harvard
        # Dataverse doi:10.7910/DVN/LEJUQZ, file IdealpointestimatesFP_2026FP.csv, 1946-2025)
        "un_ideal_points": csv_data("https://dataverse.harvard.edu/api/access/datafile/14098429"),
        # R3: central bank liquidity lines 2000-2025 (Bahaj, Fuchs & Reis, "The Global Network
        # of Liquidity Lines", JIE 2026; vintage 3, Jan 2026), incl. PBoC RMB swap lines
        "swap_lines": csv_data("https://r2rsquaredlse.github.io/web-lines/liquidity_lines_0126.csv"),
        # R3: UN M49 regions by ISO code (lukes/ISO-3166-Countries-with-Regional-Codes),
        # for the Asia dummy
        "regions": csv_data("https://raw.githubusercontent.com/lukes/ISO-3166-Countries-with-Regional-Codes/master/all/all.csv"),
        # R6 (14_chf.py): BIS nominal effective exchange rates, broad basket, daily
        # (CHF, JPY, USD; increase = appreciation)
        "eer": bis_data("WS_EER", "D.N.B.CH+JP+US", start="1999-01-01"),
        # R6b (14_chf.py): Swiss import price index (BFS, reported to Eurostat STS), monthly
        # from 2003-05, 2021 = 100; B-D = industry total (mining, manufacturing, energy), C =
        # manufactured goods. The BFS publishes no API for producer and import prices.
        "import_prices_ch": csv_data("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/"
                                     "sts_inpi_m/M.PRC_IMP.CPA_B-D+CPA_C.NSA.I21.CH?format=SDMX-CSV"),
        # R6b: Brent crude oil price, USD per barrel, monthly (IMF via FRED), control variable
        "oil": fred_data("POILBREUSDM"),
        # R4 (12_gold_sanctions.py): IMF International Liquidity, annual (end of year), all
        # countries: gold reserves in fine troy ounces (RGV), reserves excluding gold (RXF11) and
        # total reserves with gold at market value (TRGMV), both in USD
        "gold_reserves": imf_data("IL", ".RGV_REVS+RXF11_REVS+TRGMV_REVS.FTO+USD.A", start="2010"),
        # R4: Alliance Treaty Obligations and Provisions (ATOP) 5.1, dyad-year file, 1815-2018
        # (Leeds et al. 2002); COW country codes
        "atop": zip_csv_data("http://www.atopdata.org/uploads/6/9/1/3/69134503/atop_5.1__.csv_.zip",
                             "ATOP 5.1 (.csv)/atop5_1dy.csv"),
        # R4: ATOP 5.1 alliance-level file (obligations per treaty, e.g. defence)
        # R5 (13_oil_potential.py): UN Comtrade, imports (CIF, USD) of crude oil (HS 2709) and
        # petroleum gases incl. LNG (HS 2711) - world totals by reporter (+ all goods, TOTAL) and
        # bilateral imports of China, India and the BRICS members by partner; Malaysia's reported
        # exports to China (to measure relabelled Iranian and Venezuelan oil)
        "comtrade_world": comtrade_data([dict(period=y, partnerCode=0, flowCode="M", cmdCode=c)
                                         for y in COMTRADE_YEARS for c in ("2709", "2711", "TOTAL")]),
        "comtrade_bilateral": comtrade_data([dict(period=y, reporterCode=r, flowCode="M", cmdCode="2709,2711")
                                             for y in COMTRADE_YEARS for r in COMTRADE_IMPORTERS]),
        "comtrade_mys": comtrade_data([dict(period=y, reporterCode=458, partnerCode=156, flowCode="X", cmdCode="2709")
                                       for y in COMTRADE_YEARS]),
        "atop_alliances": zip_csv_data("http://www.atopdata.org/uploads/6/9/1/3/69134503/atop_5.1__.csv_.zip",
                                       "ATOP 5.1 (.csv)/atop5_1a.csv"),
        }

raw_queue = list(data.keys())

# Modification time
for k in raw_queue:
    name = str(k + ".csv")
    path = Path(Parent, "data/raw", name)
    if not path.exists():               # new dataset, not cached yet
        print(f'{name}: not cached yet')
        continue
    m_time = os.path.getmtime(path)
    dt = datetime.datetime.fromtimestamp(m_time)
    print(f'{name} modified on:', dt)


# == ATTENTION: only un-exit if you want to make a new API call ==
exit("Exit to avoid new API calls. Remove this line to download new data from the APIs.")

# –– cache raw data ––

for k in raw_queue:
    name = str(k + ".csv")
    print(name)
    filepath = Path(Parent, "data/raw", name)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    data[k].to_csv(filepath)

# Download log: when each dataset was last downloaded. 17_export_overleaf.py turns it into the
# access dates of the data sources in the paper (references.bib, Appendix A).
log_path = Path(Parent, "data", "download_log.csv")
download_log = (pd.read_csv(log_path, index_col="dataset") if log_path.exists()
                else pd.DataFrame(columns=["downloaded"]).rename_axis("dataset"))
downloaded_at = datetime.datetime.now().isoformat(timespec="seconds")
for k in raw_queue:
    download_log.loc[k, "downloaded"] = downloaded_at
download_log.sort_index().to_csv(log_path)
print("download log:", log_path)


# –– cache processed data ––

def tidy_bis(df, col, name):
    """Long BIS CSV -> wide table: drop empty (non-survey) periods, one column per `col`."""
    return (df.dropna(subset=["OBS_VALUE"])
              .pivot(index="TIME_PERIOD", columns=col, values="OBS_VALUE")
              .rename(columns={"TO1": "Total"})       # TO1 = all currencies
              .rename_axis(columns=name))


def to_period(df, freq):
    """String/int dates -> PeriodIndex so datasets can be aligned and merged."""
    df.index = pd.PeriodIndex(df.index.astype(str), freq=freq)
    df.index.name = "date"
    return df

reserves = (data["reserves"].droplevel(["COUNTRY", "INDICATOR", "TYPE_OF_TRANSFORMATION",
                                "FREQUENCY", "SCALE", "METHODOLOGY"])
                    .unstack("FXR_CURRENCY")
                    .rename(columns=lambda c: c.removeprefix("CI_"))
                    .rename(columns={"T": "Total"})
                    .rename_axis(columns="currency") / 1e6)

exports = (data["exports"].droplevel(["INDICATOR", "COUNTERPART_COUNTRY", "FREQUENCY",
                              "OVERLAP", "SCALE", "METHODOLOGY"])
                  .unstack("COUNTRY")
                  .rename(columns={"G163": "EA", "G998": "EU", "G001": "Total"})
                  .rename_axis(columns="country") / 1e6)

exports_intra_EA = (data["exports_intra_EA"].droplevel(["INDICATOR", "COUNTERPART_COUNTRY", "FREQUENCY","OVERLAP", "SCALE", "METHODOLOGY"])
                  .unstack("COUNTRY")
                  .rename(columns={"G163": "EA"})
                  .rename_axis(columns="country") / 1e6)

exports_intra_EU = (data["exports_intra_EU"].droplevel(["INDICATOR", "COUNTERPART_COUNTRY", "FREQUENCY",
                              "OVERLAP", "SCALE", "METHODOLOGY"])
                  .unstack("COUNTRY")
                  .rename(columns={"G998": "EU"})
                  .rename_axis(columns="country") / 1e6)

imports = (data["imports"].droplevel(["INDICATOR", "COUNTERPART_COUNTRY", "FREQUENCY",
                              "OVERLAP", "SCALE", "METHODOLOGY"])
                  .unstack("COUNTRY")
                  .rename(columns={"G163": "EA", "G998": "EU", "G001": "Total"})
                  .rename_axis(columns="country") / 1e6)

imports_intra_EA = (data["imports_intra_EA"].droplevel(["INDICATOR", "COUNTERPART_COUNTRY", "FREQUENCY",
                              "OVERLAP", "SCALE", "METHODOLOGY"])
                  .unstack("COUNTRY")
                  .rename(columns={"G163": "EA"})
                  .rename_axis(columns="country") / 1e6)

imports_intra_EU = (data["imports_intra_EU"].droplevel(["INDICATOR", "COUNTERPART_COUNTRY", "FREQUENCY",
                              "OVERLAP", "SCALE", "METHODOLOGY"])
                  .unstack("COUNTRY")
                  .rename(columns={"G998": "EU"})
                  .rename_axis(columns="country") / 1e6)

fx_snb = data["fx_snb"].pivot(index="Date", columns="D0", values="Value") # one column per currency, index = quarter
fx_snb = (fx_snb.rename(columns={"ICHF0": "USD", "ICHF1": "EUR", "ICHF2": "JPY",
                                 "ICHF3": "GBP", "ICHF4": "CAD", "ICHF5": "Other",
                                 "ICHF6": "Total"})
                .rename_axis(columns="currency"))

invoicing = (invoicing_raw
               .drop(columns="imfcode")
               .rename(columns=lambda c: c.removesuffix("_20"))
               .rename(columns={"ISO3C": "country", "year": "date"})
               .set_index(["date", "country"])
               .dropna(how="all")                      # 4,716 -> 1,953 rows
               .sort_index())
invoicing.index = invoicing.index.set_levels(pd.PeriodIndex(invoicing.index.levels[0].astype(str), freq="Y"), level="date")
invoicing.columns = pd.MultiIndex.from_tuples(          # ExportUSD -> (Export, USD)
        [(c[:6], c[6:]) for c in invoicing.columns], names=["flow", "currency"])

# IMTS annual exports of the invoicing economies (USD): years x countries. Economies that
# IMTS does not report (AND, TWN, UVK) are absent.
exports_invoicing_weights = (data["exports_invoicing_weights"].reset_index()
                                .pivot_table(index="TIME_PERIOD", columns="COUNTRY", values="value")
                                .rename_axis(index="year", columns="country"))
exports_invoicing_weights.index = exports_invoicing_weights.index.astype(int)

# IMTS bilateral trade (R3): one row per (year, country); goods trade (exports + imports)
# with China and with the United States as % of the country's trade with the world.
# Reporter-side data; China and the US themselves have no share with themselves (NaN).
tb = (data["trade_bilateral"].reset_index()
        .pivot_table(index=["TIME_PERIOD", "COUNTRY"], columns=["COUNTERPART_COUNTRY", "INDICATOR"],
                     values="value"))
trade_total = tb.T.groupby(level="COUNTERPART_COUNTRY").sum(min_count=2).T   # X + M per partner
trade_bilateral = pd.DataFrame({
    "trade_world": trade_total["G001"],
    "trade_china": trade_total["CHN"],
    "trade_usa": trade_total["USA"],
    "share_china": trade_total["CHN"] / trade_total["G001"] * 100,
    "share_usa": trade_total["USA"] / trade_total["G001"] * 100,
}).rename_axis(index=["year", "country"])

# PBoC RMB swap lines (R3): one row per recipient with the date of its first RMB swap line
# and the number of agreements (incl. renewals). Lines that China provides in USD
# (Chiang Mai Initiative, BRICS reserve arrangement) are not RMB infrastructure and are
# dropped. "EA" = euro area (line with the ECB).
sl = data["swap_lines"]
sl = sl[(sl["ISO_source"] == "CHN") & (sl["currency_of_deal"] == "CNY")].copy()
sl["start_date"] = pd.to_datetime(sl["start_date"], format="%m/%d/%Y")
swap_lines = (sl.groupby("ISO_recipient")
                .agg(country_name=("recipient_country", "first"),
                     first_swap_line=("start_date", "min"),
                     n_agreements=("deal_ID", "count"))
                .rename_axis(index="country"))

# BIS IDS: collapse the euro legacy currencies into one column "EUR_legacy"
debt = tidy_bis(data["debt"], "ISSUE_CUR", "currency")
legacy_cols = [c for c in EUR_LEGACY if c in debt.columns]
debt["EUR_legacy"] = debt[legacy_cols].sum(axis=1, min_count=1)
debt = debt.drop(columns=legacy_cols)

# BIS Triennial IR derivatives: same collapse into "EUR_legacy"
ir = tidy_bis(data["ir"], "DER_CURR_LEG1", "currency")
legacy_cols = [c for c in EUR_LEGACY_TOV if c in ir.columns]
ir["EUR_legacy"] = ir[legacy_cols].sum(axis=1, min_count=1)
ir = ir.drop(columns=legacy_cols)

# FRED broad dollar index: end-of-quarter values (last daily observation of each quarter,
# matching COFER's end-of-quarter positions). Spliced: DTWEXBGS where available, before
# that DTWEXB rescaled by the ratio of the two indices in 2006Q1.
dxy = pd.concat({
    sid: pd.to_numeric(data[k][sid], errors="coerce")
    for k, sid in [("dxy", "DTWEXBGS"), ("dxy_old", "DTWEXB")]
}, axis=1)
dxy.index = pd.to_datetime(dxy.index)
dxy = dxy.resample("QE").last()
splice_factor = (dxy["DTWEXBGS"] / dxy["DTWEXB"]).dropna().iloc[0]   # first common quarter
dxy["DXY"] = dxy["DTWEXBGS"].fillna(dxy["DTWEXB"] * splice_factor)
dxy.index = dxy.index.to_period("Q")
dxy.index.name = "date"

# Add internal-trade tables to export and import tables
exports["EA_intra"] = exports_intra_EA["EA"]
exports["EU_intra"] = exports_intra_EU["EU"]
imports["EA_intra"] = imports_intra_EA["EA"]
imports["EU_intra"] = imports_intra_EU["EU"]

data_clean = {
    # BIS Triennial turnover
    "fx": to_period(tidy_bis(data["fx"], "DER_CURR_LEG1", "currency"), "Y"),
    # (fx has an extra DEM column for 1989-1998; ir has EUR_legacy, see EUR_LEGACY_TOV)
    "ir": to_period(ir, "Y"),
    # BIS LBS
    "deposits": to_period(tidy_bis(data["deposits"], "L_DENOM", "currency"), "Q"),
    # BIS International Debt Securities (IDS)
    # (EUR_legacy = sum of euro predecessor currencies, see EUR_LEGACY)
    "debt": to_period(debt, "Q"),
    # IMF COFER
    "reserves": to_period(reserves, "Q"),
    # IMF IMTS (FOB)
    "exports": to_period(exports, "Q"),
    # IMF IMTS (CIF)
    "imports": to_period(imports, "Q"),
    # SNB foreign currency investments by currency, CHF mn
    "fx_snb": to_period(fx_snb, "Q"),
    # BIS exchange rates, end of quarter, units of currency per USD (one column per currency)
    "fx_rates": to_period(tidy_bis(data["fx_rates"], "CURRENCY", "currency"), "Q"),
    # FRED broad dollar index, end of quarter; "DXY" = spliced series (see above)
    "dxy": dxy,
    # Trade invoicing (Boz et al., 2025)
    "invoicing": invoicing,
    # IMF IMTS annual exports (USD), weights for the invoicing shares in 05
    "exports_invoicing_weights": exports_invoicing_weights,
    # R3: trade with China / US as % of total goods trade, (year, country)
    "trade_bilateral": trade_bilateral,
    # R3: PBoC RMB swap lines, first date per recipient (Bahaj, Fuchs & Reis)
    "swap_lines": swap_lines,
}

clean_queue = list(data_clean.keys())

# Raw-only datasets: merged into other tables above, or read directly from data/raw
# by the analysis scripts (08_safe_haven.py, 09_determinants.py, 11_rmb_infra.py, 14_chf.py,
# 16_event_study.py).
RAW_ONLY = {"exports_intra_EA", "exports_intra_EU", "imports_intra_EA", "imports_intra_EU",
            "dxy_old", "fred_safe_haven", "fred_stress", "snb_yields", "jgb_yields",
            "weo_NGDPD", "weo_GGXWDG_NGDP", "kaopen", "wgi_rl", "un_ideal_points", "regions", "eer",
            "import_prices_ch", "oil", "gold_reserves", "atop",
            "atop_alliances", "comtrade_world", "comtrade_bilateral", "comtrade_mys"}
assert set(clean_queue) - {"invoicing"} == set(raw_queue) - RAW_ONLY, "clean_queue deviates from raw_queue"

for k in clean_queue:
    name = str(k + ".csv")
    print(name)
    filepath = Path(Parent, "data/processed", name)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    data_clean[k].to_csv(filepath)