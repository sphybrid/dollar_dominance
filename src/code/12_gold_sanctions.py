"""R4: sanctions risk and central bank gold purchases (cross-section).

Question: did central banks of countries politically further from the US shift more into gold
after 2022?

    dGoldShare_i(2021->2025) = a + b1*GeoDist_i + b2*Alliance_i + b3*BRICS_i + b4*Reserves/GDP_i + u_i

- About 100 countries. Gold share of reserves at a CONSTANT gold price (otherwise the price rise
  is measured): gold volume (fine troy ounces) x fixed price / (FX reserves + that gold value).
- GeoDist: UN General Assembly ideal-point distance to the US (Bailey, Strezhnev & Voeten;
  data/raw/un_ideal_points.csv). Alliance: formal alliance with the US (ATOP). BRICS: member dummy.
- Robust (HC1) standard errors. Number for the text: b1, plus a scatter (GeoDist vs change in
  gold share) with Russia and China marked.
- Robustness: without Russia and China; placebo period 2016-2020.
- Distinguishes "forced" (Russia) from "voluntary but geopolitically motivated" (others).
Data: IMF IFS / IRFCL (gold volume, total reserves), World Gold Council; UN voting; ATOP.
"""

# Decision (Paul, 21 Nov 2026): alliances from ATOP (Alliance Treaty Obligations and Provisions),
# not a hand-coded list.
# Implementation choices (21 Nov 2026):
# - Data: IMF International Liquidity (IL, annual, end of year): gold volume, reserves excluding
#   gold, total reserves at market value. Constant gold price = median implied market price at
#   end-2021 (USD ~1,820/oz). End year 2025; countries without 2025 data (13, incl. Russia) 2024.
# - Alliance = defence pact with the US in ATOP's last year (2018), excluding the OAS Charter
#   (Paul, 21 Nov 2026): NATO, Rio Treaty (current parties), bilateral pacts (Japan, Korea,
#   Philippines, Australia, ...). ATOP codes the OAS Charter (atopid 3150) as a defence pact,
#   which would make every OAS member a US ally (incl. Nicaragua, Venezuela, which left the Rio
#   Treaty, atopid 3075, in 2014-2015); it measures membership in the Americas, not security
#   dependence. Added by hand: North Macedonia (joined NATO on 27 March 2020, NATO news release;
#   after ATOP's last year).
#   Rio Treaty exits per ATOP: Mexico 2004, Bolivia and Nicaragua 2014, Venezuela 2015, Ecuador
#   2016. Preble & Lee (2025, Stimson Center) confirm Mexico (effective 6 Sep 2004, after the
#   two-year notice of Art. 25) and the later exits of Bolivia, Ecuador, Nicaragua, Venezuela, but
#   date Venezuela's exit to 2013; Venezuela "rejoined" in August 2019 through the opposition-led
#   National Assembly (Guaido), disputed and after ATOP's last year -> not coded as an ally.
#   ATOP's broader "any alliance" also counts consultation and non-aggression pacts (incl.
#   Russia, China), so it is not used.
# - Regressors measured in the first year (2021; placebo 2016). US excluded (distance 0).
# - Additional dependent variable: net gold purchases (volume change at the constant price, % of
#   first-year reserves), because the gold share also moves with FX reserves.

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
RAW, RES, FIG = ROOT / "data" / "raw", ROOT / "results", ROOT / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})

# BRICS members by 2025 (original five, 2024 enlargement, Indonesia January 2025). Saudi Arabia
# was invited but has not confirmed membership -> not coded as a member.
BRICS = ["BRA", "RUS", "IND", "CHN", "ZAF", "EGY", "ETH", "IRN", "ARE", "IDN"]
ATOP_YEAR = 2018           # last year in ATOP 5.1
OAS_CHARTER = 3150         # ATOP id of the OAS Charter (1948), not counted as a defence pact
ALLIES_ADDED = {"MKD"}     # joined NATO after 2018 but before 2021 (North Macedonia, March 2020)
X_VARS = ["geo_dist", "alliance", "brics", "res_gdp"]
LABELS = {"geo_dist": "UN voting distance to the US", "alliance": "Defence pact with the US (ATOP)",
          "brics": "BRICS member", "res_gdp": "Reserves (% of GDP)", "const": "Constant"}

# ---- gold volume and reserves (IMF International Liquidity, end of year) --------------------
g = pd.read_csv(RAW / "gold_reserves.csv")
g = g.pivot_table(index=["COUNTRY", "TIME_PERIOD"], columns="INDICATOR", values="value")
g = g.rename(columns={"RGV_REVS": "gold_oz", "RXF11_REVS": "res_x_gold", "TRGMV_REVS": "res_total_mv"})
# constant gold price: median implied market price at end-2021 (gold at market value / ounces)
implied = ((g["res_total_mv"] - g["res_x_gold"]) / g["gold_oz"]).xs(2021, level="TIME_PERIOD")
P_GOLD = float(implied[(g.xs(2021, level="TIME_PERIOD")["gold_oz"] > 1e6)].median())
g["gold_const"] = g["gold_oz"] * P_GOLD
g["gold_share"] = 100 * g["gold_const"] / (g["res_x_gold"] + g["gold_const"])     # % of reserves
g["res_const"] = g["res_x_gold"] + g["gold_const"]

# Section 6.1 (paper): gold share of world reserves at MARKET value, all reporters with both series
# (not the constant gold price above). 2025 is left out of the text: fewer reporters so far.
w = g.dropna(subset=["res_total_mv", "res_x_gold"])
w = w[(w["res_total_mv"] >= w["res_x_gold"]) & ~w.index.get_level_values("COUNTRY").str.contains(r"\d")]
tot = w.groupby("TIME_PERIOD")[["res_total_mv", "res_x_gold"]].sum()
world_gold = (100 * (1 - tot["res_x_gold"] / tot["res_total_mv"])).round(1)
print("Gold share of world reserves at market value (%):", world_gold.to_dict())
print("  reporters per year:", w.groupby("TIME_PERIOD").size().to_dict())
RES.mkdir(exist_ok=True)
pd.DataFrame({"gold_share_market_value_pct": world_gold,
              "reporters": w.groupby("TIME_PERIOD").size()}).to_csv(RES / "r4_world_gold_share.csv")

ideal = pd.read_csv(RAW / "un_ideal_points.csv", index_col=0)
gdp = pd.read_csv(RAW / "weo_NGDPD.csv", index_col=0)                              # USD bn
atop = pd.read_csv(RAW / "atop.csv", index_col=0)
us = atop[(atop["year"] == ATOP_YEAR) & ((atop["mem1"] == 2) | (atop["mem2"] == 2))]
cow_iso = ideal.dropna(subset=["iso3c"]).drop_duplicates("ccode", keep="last").set_index("ccode")["iso3c"]   # COW -> ISO3
partners = us["mem1"].where(us["mem1"] != 2, us["mem2"])
# defence pacts per treaty (alliance-level file); a partner is an ally if it shares at least one
# defence pact with the US other than the OAS Charter
pacts = pd.read_csv(RAW / "atop_alliances.csv", index_col=0)
defence_ids = set(pacts.loc[pacts["defense"] == 1, "atopid"]) - {OAS_CHARTER}
shared = us[[f"atopid{i}" for i in range(1, 10)]].apply(lambda r: bool(set(r.dropna().astype(int)) & defence_ids), axis=1)
defence = set(cow_iso.reindex(partners[shared]).dropna()) | ALLIES_ADDED
print(f"US defence-pact partners ({len(defence)}):", " ".join(sorted(defence)))


def sample(start: int, end: int, fallback: int | None = None) -> pd.DataFrame:
    """Cross-section: change in the gold share start -> end (pp), regressors measured in `start`.
    Countries that have not reported `end` yet use `fallback` (flag `end_year`)."""
    s = g.xs(start, level="TIME_PERIOD")
    e = g.xs(end, level="TIME_PERIOD")
    end_year = pd.Series(end, index=e.index)
    if fallback is not None:
        f = g.xs(fallback, level="TIME_PERIOD")
        add = f.index.difference(e.index)
        e = pd.concat([e, f.loc[add]])
        end_year = pd.concat([end_year, pd.Series(fallback, index=add)])
    ip = ideal[ideal["year"] == start].set_index("iso3c")["IdealPointFP"]
    df = pd.DataFrame({
        "d_gold_share": e["gold_share"] - s["gold_share"],
        "gold_share_start": s["gold_share"],
        "d_gold_moz": (e["gold_oz"] - s["gold_oz"]) / 1e6,
        # net purchases: change in volume at the constant price, % of reserves in the first year
        "gold_buy": 100 * (e["gold_oz"] - s["gold_oz"]) * P_GOLD / s["res_const"],
        "geo_dist": (ip - ip["USA"]).abs(),
        "res_gdp": 100 * (s["res_const"] / 1e9) / gdp[str(start)],
        "end_year": end_year,
    }).dropna(subset=["d_gold_share", "geo_dist", "res_gdp"])
    df = df.drop(index="USA", errors="ignore")
    df["alliance"] = df.index.isin(defence).astype(float)
    df["brics"] = df.index.isin(BRICS).astype(float)
    return df


main = sample(2021, 2025, fallback=2024)
placebo = sample(2016, 2020)
# Dependent variables: change in the gold share (design) and net gold purchases. The share also
# moves with FX reserves (e.g. Lebanon's FX reserves collapsed, euro-area NCBs hold little FX),
# so purchases measure an active shift into gold more directly.
DEP = {"d_gold_share": "Change in gold share (pp)", "gold_buy": "Net gold purchases (% of reserves)"}
SPECS = {"(1) 2021–2025": ("d_gold_share", main),
         "(2) without Russia and China": ("d_gold_share", main.drop(index=["RUS", "CHN"], errors="ignore")),
         "(3) placebo 2016–2020": ("d_gold_share", placebo),
         "(4) purchases 2021–2025": ("gold_buy", main),
         "(5) purchases, placebo 2016–2020": ("gold_buy", placebo)}

rows, est, text = {}, [], []
for name, (dep, df) in SPECS.items():
    res = sm.OLS(df[dep], sm.add_constant(df[X_VARS])).fit(cov_type="HC1")
    col = {}
    for v in X_VARS + ["const"]:
        col[LABELS[v]], col[f"SE {v}"] = res.params[v], res.bse[v]
        est.append(dict(spec=name, stat=v, estimate=res.params[v], se=res.bse[v], pvalue=res.pvalues[v]))
    sd = df["geo_dist"].std()
    col["+1 SD voting distance (pp)"] = sd * res.params["geo_dist"]
    col["R²"], col["Observations"] = res.rsquared, int(res.nobs)
    est += [dict(spec=name, stat="sd_geo_dist", estimate=sd, se=None, pvalue=None),
            dict(spec=name, stat="r2", estimate=res.rsquared, se=None, pvalue=None),
            dict(spec=name, stat="observations", estimate=int(res.nobs), se=None, pvalue=None),
            dict(spec=name, stat="mean_dep", estimate=df[dep].mean(), se=None, pvalue=None),
            dict(spec=name, stat="dependent", estimate=dep, se=None, pvalue=None)]
    col["Mean of dependent variable"] = df[dep].mean()
    rows[name] = col
    text.append(f"=== {name}: {DEP[dep]}\n{res.summary().as_text()}\n")
    print(f"R4 {name}: b1 (UN distance) = {res.params['geo_dist']:+.2f} pp (SE {res.bse['geo_dist']:.2f}, "
          f"p {res.pvalues['geo_dist']:.3f}); +1 SD ({sd:.2f}) -> {sd * res.params['geo_dist']:+.2f} pp; "
          f"alliance {res.params['alliance']:+.2f} (p {res.pvalues['alliance']:.3f}); BRICS {res.params['brics']:+.2f} "
          f"(p {res.pvalues['brics']:.3f}); N = {int(res.nobs)}, mean dep. {df[dep].mean():.2f}")

RES.mkdir(exist_ok=True)
pd.DataFrame(est).to_csv(RES / "r4_estimates.csv", index=False)
main.sort_values("d_gold_share", ascending=False).to_csv(RES / "r4_sample.csv")
(RES / "r4_gold_regression.txt").write_text(
    "R4: dGoldShare_i = a + b1 GeoDist_i + b2 Alliance_i + b3 BRICS_i + b4 Reserves/GDP_i + u_i; HC1 SE\n"
    f"Gold at a constant price of USD {P_GOLD:,.0f} per ounce (median implied price, end-2021). "
    f"End year 2025; countries without 2025 data use 2024: {', '.join(main.index[main['end_year'] == 2024])}\n\n"
    + "\n".join(text))
table = pd.DataFrame(rows)
ld.save_table(
    table, "r4_gold_table",
    title="Table R4: Political distance to the US and the change in central banks' gold share",
    note=(f"Own calculations. OLS; dependent variable (1)-(3): change in the gold share of reserves (pp); (4)-(5): net "
          f"gold purchases (change in volume) in % of reserves in the first year; gold valued at a "
          f"constant USD {P_GOLD:,.0f} per ounce (end-2021). Regressors in the first year: absolute distance to the US "
          "ideal point in UN General Assembly votes; defence pact with the US in 2018 (ATOP 5.1, last year; NATO, Rio "
          "Treaty, bilateral pacts; OAS Charter not counted; North Macedonia added, NATO 2020); BRICS "
          "member by 2025; reserves in % of GDP. (1) end year 2025, 2024 for countries without 2025 data (incl. "
          "Russia); (3), (5) placebo 2016–2020. Heteroskedasticity-robust (HC1) standard errors (SE). Sources: IMF "
          "International Liquidity and WEO; Bailey, Strezhnev & Voeten (2017); ATOP."),
    indented=[r for r in table.index if r.startswith("SE")],
    decimals={**{r: 2 for r in table.index}, "R²": 2, "Observations": 0})

# ---- scatter: UN voting distance vs change in gold share, 2021-2025 ---------------------------
fig, ax = plt.subplots(figsize=(7, 4.2))
oth = main[(main["alliance"] == 0) & (main["brics"] == 0)]
ax.scatter(oth["geo_dist"], oth["d_gold_share"], s=18, color="#b4b2a9", alpha=0.8, label="Other countries", lw=0)
al = main[main["alliance"] == 1]
ax.scatter(al["geo_dist"], al["d_gold_share"], s=18, color="#1f77b4", alpha=0.85, label="Defence pact with the US", lw=0)
br = main[main["brics"] == 1]
ax.scatter(br["geo_dist"], br["d_gold_share"], s=26, color="#d62728", alpha=0.9, label="BRICS member", lw=0)
b = sm.OLS(main["d_gold_share"], sm.add_constant(main["geo_dist"])).fit().params
xs = np.linspace(main["geo_dist"].min(), main["geo_dist"].max(), 50)
ax.plot(xs, b["const"] + b["geo_dist"] * xs, color="#52514e", lw=1, ls="--")
lab = set(main.nlargest(8, "d_gold_share").index) | {"RUS", "CHN", "IND", "TUR"}
for iso in lab & set(main.index):
    ax.annotate(iso, (main.loc[iso, "geo_dist"], main.loc[iso, "d_gold_share"]), fontsize=7,
                xytext=(3, 2), textcoords="offset points", color="#3d3d3a",
                fontweight="bold" if iso in ("RUS", "CHN") else "normal")
ax.axhline(0, color="#52514e", lw=0.8)
ax.set_xlabel("UN voting distance to the US, 2021")
ax.set_ylabel("Change in gold share of reserves, 2021–2025 (pp)")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(axis="y", color="#e4e3df", lw=0.8)
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(FIG / "r4_gold_scatter_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG / "r4_gold_scatter_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.text(0.01, -0.02, f"Gold at a constant USD {P_GOLD:,.0f} per ounce (end-2021). Dashed: OLS fit. Russia and "
         f"{int((main['end_year'] == 2024).sum()) - 1} other countries: 2021–2024 (no 2025 data).\nSources: IMF International Liquidity; Bailey, Strezhnev & Voeten (2017); ATOP 5.1.",
         fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG / "r4_gold_scatter.png", dpi=300, bbox_inches="tight")
plt.close("all")
print("saved", FIG / "r4_gold_scatter.png")
