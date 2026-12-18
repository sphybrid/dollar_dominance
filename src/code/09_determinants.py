"""Table B5 (Section 5): determinants of currency internationalisation, United States vs euro area vs China.

Rows (latest year; 2001 values for comparison, WGI 2015):
  - share of world GDP at market exchange rates (IMF WEO, NGDPD; PPP share PPPSH quoted in the notes)
  - share of world goods exports (IMF IMTS; euro area = extra-euro-area exports, as in 03/06)
  - general government gross debt (external and domestic), % of GDP (IMF WEO, GGXWDG_NGDP)
  - capital account openness (Chinn-Ito index, normalised 0-1)
  - rule of law (World Bank WGI, estimate, approx. -2.5 to +2.5)
Euro area: WEO aggregate "EURO" for GDP and debt; Chinn-Ito and WGI are GDP-weighted
averages of the member states.

Data (downloaded by 01_download.py into data/raw/): weo_NGDPD.csv, weo_GGXWDG_NGDP.csv,
kaopen.csv, wgi_rl.csv.
Output: data/processed/determinants.csv; results/determinants_table.{html,csv} (for Word).
"""
from pathlib import Path
import pandas as pd
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
EURO_AREA = ["AUT", "BEL", "BGR", "CYP", "DEU", "ESP", "EST", "FIN", "FRA", "GRC", "HRV",
             "IRL", "ITA", "LTU", "LUX", "LVA", "MLT", "NLD", "PRT", "SVK", "SVN"]  # BGR from 2026
YEAR, BASE = 2025, 2001


def weo(indicator: str) -> pd.DataFrame:
    """IMF DataMapper (WEO): economies x years."""
    df = pd.read_csv(RAW / f"weo_{indicator}.csv", index_col=0)
    df.columns = df.columns.astype(int)
    return df


def kaopen() -> pd.Series:
    """Chinn-Ito index (normalised 0-1), latest year, by ISO3 code."""
    k = pd.read_csv(RAW / "kaopen.csv", index_col=0)
    k = k[k.year == k.year.max()]
    print("Chinn-Ito year:", k.year.max())
    return k.set_index("ccode")["ka_open"]


def wgi_rule_of_law() -> pd.Series:
    """WGI rule of law estimate, ISO3 codes x years."""
    w = pd.read_csv(RAW / "wgi_rl.csv", index_col=0).dropna(subset=["iso3"]).drop_duplicates(["iso3", "year"])  # aggregates have no iso3
    print("WGI year:", w.year.max())
    return w.pivot(index="iso3", columns="year", values="value")


def ea_weighted(s: pd.Series, gdp: pd.Series) -> float:
    m = [c for c in EURO_AREA if c in s.index and c in gdp.index]
    return float((s[m] * gdp[m]).sum() / gdp[m].sum())


gdp, debt = weo("NGDPD"), weo("GGXWDG_NGDP")
gdp_share = 100 * gdp.loc[["USA", "EURO", "CHN"]] / gdp.loc["WEOWORLD"]

ex = ld.load_share_data()["exports_share"].copy()
ex["EA"] = ex["EA"] - ex["EA_intra"]
years = ex.index.astype(str).str[:4].astype(int)
exports = ex[["USA", "EA", "CHN"]].groupby(years).mean().T.rename(index={"EA": "EURO"})

ka, wgi = kaopen(), wgi_rule_of_law()
rl, rl_base = wgi[wgi.columns.max()], wgi[2015]   # WGI download starts in 2015
gdp_now = gdp[YEAR]

table = pd.DataFrame({
    "GDP share (%)": gdp_share[YEAR],
    f"GDP share {BASE} (%)": gdp_share[BASE],
    "Export share (%)": exports[YEAR],
    f"Export share {BASE} (%)": exports[BASE],
    "Gov. debt (% GDP)": debt.loc[["USA", "EURO", "CHN"], YEAR],
    f"Gov. debt {BASE} (% GDP)": debt.loc[["USA", "EURO", "CHN"], BASE],
    "Chinn-Ito (0-1)": [ka["USA"], ea_weighted(ka, gdp_now), ka["CHN"]],
    "Rule of law (WGI)": [rl["USA"], ea_weighted(rl, gdp_now), rl["CHN"]],
    "Rule of law 2015 (WGI)": [rl_base["USA"], ea_weighted(rl_base, gdp[2015]), rl_base["CHN"]],
}, index=["USA", "EURO", "CHN"]).rename(index={"EURO": "EA"})

print(table.round(2).T)
table.T.to_csv(PROC / "determinants.csv")
print("saved", PROC / "determinants.csv")

# --- table for the paper (results/determinants_table.{html,csv}) -------------------------
ka_year = int(pd.read_csv(RAW / "kaopen.csv", usecols=["year"]).year.max())   # as in kaopen()
rl_year = int(wgi.columns.max())
paper = table.T.rename(columns={"USA": "United States", "EA": "Euro area", "CHN": "China"})
paper.index = [f"GDP, % of world ({YEAR})", f"GDP, % of world ({BASE})",
               f"Goods exports, % of world ({YEAR})", f"Goods exports, % of world ({BASE})",
               f"Government debt, % of GDP ({YEAR})", f"Government debt, % of GDP ({BASE})",
               f"Capital account openness, Chinn-Ito 0–1 ({ka_year})",
               f"Rule of law, WGI ({rl_year})", "Rule of law, WGI (2015)"]
ld.save_table(paper, "determinants_table",
              "Determinants of international currency use: United States, euro area and China",
              "Note: GDP at market exchange rates (IMF WEO). Goods exports: share of world exports; euro area "
              "excluding intra-euro-area trade (IMF IMTS). Government debt: general government gross debt "
              "(IMF WEO). Capital account openness: Chinn-Ito index, normalised to 0 (closed) to 1 (fully open). "
              "Rule of law: World Bank Worldwide Governance Indicators estimate, approx. −2.5 (weak) to +2.5 "
              "(strong); 2015 is the first year downloaded. Euro area: IMF WEO aggregate for GDP and debt; "
              "Chinn-Ito and rule of law are GDP-weighted averages of the member states. "
              f"Values for {YEAR} may include IMF estimates. Source: IMF WEO, IMF IMTS, Chinn and Ito (2006), "
              "World Bank WGI; own calculations.",
              decimals={f"Capital account openness, Chinn-Ito 0–1 ({ka_year})": 2,
                        f"Rule of law, WGI ({rl_year})": 2, "Rule of law, WGI (2015)": 2})
