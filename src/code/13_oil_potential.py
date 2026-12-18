"""R5: potential for oil and gas trade outside the USD (scenario calculation, no regression).

Question: what share of world oil and gas trade takes place between partners that could settle
in local currency?

    Potential = sum_{exporter in E} sum_{importer in I} X_oil/gas / sum X_oil/gas, world

Three scenarios with a growing exporter set E:
  (a) sanctioned exporters only (Russia, Iran, Venezuela) -> China and India
  (b) (a) + Gulf states -> China
  (c) all BRICS members among each other
Data: UN Comtrade (HS 2709 crude oil, 2711 natural gas) or Energy Institute Statistical Review.
Number for the text: upper bound of oil trade that could realistically move out of the USD,
compared with oil's share in all dollar payments and in world trade.
Supplement: consequences for reserves (exporters selling in RMB tend to hold more RMB).
"""

# Decision (Paul, 21 Nov 2026): use the UN Comtrade API (HS 2709, 2711); if that does not work,
# the Energy Institute Statistical Review suffices.
# Implementation choices (21 Nov 2026):
# - UN Comtrade public API (01_download.py: comtrade_world, comtrade_bilateral, comtrade_mys).
#   Flows are measured from the IMPORTER side (CIF, USD): Russia, Iran and Venezuela no longer
#   report their exports, while China, India and most BRICS importers report imports by origin.
# - Oil and gas = HS 2709 (crude oil) + HS 2711 (petroleum gases, incl. LNG and pipeline gas).
# - World oil and gas trade = sum of all reporters' imports from the world. Main year 2024; 2021 =
#   before the sanctions on Russia; 2025 is not yet complete (fewer reporters).
# - Relabelled oil: China reports crude imports from Iran and Venezuela as imports from Malaysia
#   (ship-to-ship transfers; Reuters, 21 Nov 2025, "Surging Chinese imports of Indonesia oil point
#   to rebranded Iranian crude": China's customs show more Malaysian oil than Malaysia produces).
#   In 2025 part of it is declared as Indonesian instead (same article) - relevant if 2025 is used. China's crude imports from Malaysia minus Malaysia's reported crude
#   exports to China are attributed to the sanctioned exporters ("adjusted").
# - BRICS: the 10 members by 2025 as in R4 (Saudi Arabia invited, not confirmed). Russia, Iran, the
#   UAE and Ethiopia report no imports for 2024, so (c) misses their (small) oil and gas imports.

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
RAW, RES, FIG = ROOT / "data" / "raw", ROOT / "results", ROOT / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})

M49 = {"CHN": 156, "IND": 699, "RUS": 643, "IRN": 364, "VEN": 862, "MYS": 458, "SAU": 682, "ARE": 784,
       "KWT": 414, "QAT": 634, "OMN": 512, "BHR": 48, "BRA": 76, "ZAF": 710, "EGY": 818, "ETH": 231, "IDN": 360}
SANCTIONED = ["RUS", "IRN", "VEN"]
GULF = ["SAU", "ARE", "KWT", "QAT", "OMN", "BHR"]          # Gulf Cooperation Council
BRICS = ["BRA", "RUS", "IND", "CHN", "ZAF", "EGY", "ETH", "IRN", "ARE", "IDN"]
YEARS = [2021, 2024]
OILGAS = [2709, 2711]

world = pd.read_csv(RAW / "comtrade_world.csv", index_col=0)
bil = pd.read_csv(RAW / "comtrade_bilateral.csv", index_col=0)
mys = pd.read_csv(RAW / "comtrade_mys.csv", index_col=0).set_index("period")["primaryValue"]
world["cmdCode"] = world["cmdCode"].astype(str)
bil["cmdCode"] = bil["cmdCode"].astype(int)


def flows(year, exporters, importers, cmds=OILGAS):
    """Imports (USD) reported by `importers` from `exporters`, summed."""
    b = bil[(bil["period"] == year) & bil["reporterCode"].isin([M49[i] for i in importers])
            & bil["partnerCode"].isin([M49[e] for e in exporters]) & bil["cmdCode"].isin(cmds)
            & (bil["reporterCode"] != bil["partnerCode"])]
    return b["primaryValue"].sum()


def relabelled(year):
    """China's crude imports 'from Malaysia' in excess of Malaysia's reported crude exports to China."""
    return max(flows(year, ["MYS"], ["CHN"], [2709]) - mys.get(year, 0.0), 0.0)


rows, out = [], {}
for y in YEARS:
    wy = world[world["period"] == y].groupby("cmdCode")["primaryValue"].sum()
    total_oilgas, total_goods = wy["2709"] + wy["2711"], wy["TOTAL"]
    adj = relabelled(y)
    a = flows(y, SANCTIONED, ["CHN", "IND"])
    scen = {
        "(a) Sanctioned exporters → China, India (reported)": a,
        "(a') Sanctioned exporters → China, India (adjusted)": a + adj,
        "(b) (a') + Gulf states → China": a + adj + flows(y, GULF, ["CHN"]),
        "(c) BRICS among each other (adjusted)": flows(y, BRICS, BRICS) + adj,
    }
    for name, v in scen.items():
        rows.append(dict(year=y, scenario=name, usd_bn=v / 1e9, pct_oilgas=100 * v / total_oilgas,
                         pct_goods=100 * v / total_goods))
    rows.append(dict(year=y, scenario="World oil and gas trade", usd_bn=total_oilgas / 1e9, pct_oilgas=100.0,
                     pct_goods=100 * total_oilgas / total_goods))
    out[y] = dict(relabelled_bn=adj / 1e9, oilgas_share_of_goods=100 * total_oilgas / total_goods,
                  crude_bn=wy["2709"] / 1e9, gas_bn=wy["2711"] / 1e9)
    print(f"R5 {y}: world oil and gas imports USD {total_oilgas / 1e9:,.0f} bn "
          f"({100 * total_oilgas / total_goods:.1f}% of goods trade); relabelled via Malaysia {adj / 1e9:.1f} bn")
    for name, v in scen.items():
        print(f"   {name}: USD {v / 1e9:,.0f} bn = {100 * v / total_oilgas:.1f}% of oil and gas trade, "
              f"{100 * v / total_goods:.2f}% of goods trade")

res = pd.DataFrame(rows)
RES.mkdir(exist_ok=True)
res.to_csv(RES / "r5_estimates.csv", index=False)
pd.DataFrame(out).T.rename_axis("year").to_csv(RES / "r5_world_totals.csv")
table = res.pivot(index="scenario", columns="year")[["usd_bn", "pct_oilgas", "pct_goods"]]
table = table.reindex(list(dict.fromkeys(res["scenario"])))
table.columns = [f"{ {'usd_bn': 'USD bn', 'pct_oilgas': '% of oil and gas trade', 'pct_goods': '% of goods trade'}[m]}, {y}"
                 for m, y in table.columns]
table = table[[c for y in YEARS for c in table.columns if c.endswith(str(y))]]
ld.save_table(
    table.T, "r5_oil_potential_table",
    title="Table R5: Oil and gas trade between partners that could settle outside the US dollar",
    note=("Own calculations. Imports of crude oil (HS 2709) and petroleum gases incl. LNG (HS 2711), CIF, reported by "
          "the importing country. Sanctioned exporters: Russia, Iran, Venezuela; Gulf states: GCC members; BRICS: 10 "
          "members by 2025. Adjusted: China's crude imports reported as from Malaysia in excess of Malaysia's reported "
          "exports to China, attributed to Iran and Venezuela. World: sum of all reporters' imports. Source: UN Comtrade."),
    decimals={c: (0 if c.startswith("USD") else 2 if "goods" in c else 1) for c in table.columns})

# ---- figure: potential as % of world oil and gas trade, 2021 vs 2024 ---------------------------
sc = [s for s in dict.fromkeys(res["scenario"]) if s.startswith("(")]
fig, ax = plt.subplots(figsize=(7, 3.2))
h = 0.38
for k, (y, col) in enumerate(zip(YEARS, ["#b4b2a9", "#d62728"])):
    v = res[res["year"] == y].set_index("scenario").loc[sc, "pct_oilgas"]
    pos = [i + (k - 0.5) * h for i in range(len(sc))]
    ax.barh(pos, v, height=h, color=col, label=str(y))
    for p_, x in zip(pos, v):
        ax.text(x + 0.3, p_, f"{x:.1f}%", va="center", fontsize=7.5, color="#3d3d3a")
ax.set_yticks(range(len(sc)), [s.replace(" (", "\n(", 1) if len(s) > 40 else s for s in sc], fontsize=8)
ax.invert_yaxis()
ax.set_xlabel("% of world oil and gas trade (value)")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(axis="x", color="#e4e3df", lw=0.8)
ax.legend(frameon=False, fontsize=8, loc="upper right")
fig.tight_layout()
fig.savefig(FIG / "r5_oil_potential_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG / "r5_oil_potential_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.text(0.01, -0.02, "Imports of crude oil and petroleum gases (HS 2709, 2711), reported by importers. Adjusted: incl. Iranian "
         "and Venezuelan oil\nreported by China as imports from Malaysia. Source: UN Comtrade.", fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG / "r5_oil_potential.png", dpi=300, bbox_inches="tight")
plt.close("all")
print("saved", FIG / "r5_oil_potential.png")
