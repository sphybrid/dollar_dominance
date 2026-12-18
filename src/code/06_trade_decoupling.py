"""Figure B6 (Section 5.1): decoupling of currency use from the issuer's weight in world trade.

(a) Share of world goods exports, annual: United States, euro area (extra-euro-area
    exports, as in 03_timeseries.py) and China (IMF IMTS).
(b) Latest year: issuer's share of world exports vs the currency's share in the export
    invoicing of third countries (Boz et al. ICPD 2.0, export-weighted as in
    05_heatmap_overview.py). Third countries = all reporters except the issuer:
    USD without the United States, EUR without euro-area members; China does not
    report invoicing data. Euro-area members are also left out of the USD and CNY
    averages (main variant, plotted), because about half of their exports go to other
    euro-area members and are invoiced in their own currency. Including them understates
    the dollar; excluding them restricts the sample to trade outside the euro area. The
    variant with euro-area members is printed and quoted in the note as a lower bound.

Output: figures/trade_decoupling.png (with notes) and trade_decoupling_paper.png;
trade_decoupling_slides.pdf (panel (b) only, for the presentation).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Patch
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
FIG_DIR = ROOT / "figures"
EURO_AREA = {"AUT", "BEL", "CYP", "DEU", "ESP", "EST", "FIN", "FRA", "GRC", "HRV",
             "IRL", "ITA", "LTU", "LUX", "LVA", "MLT", "NLD", "PRT", "SVK", "SVN"}
# Annual goods exports (USD, IMF IMTS) of the invoicing economies, from 01_download.py
# (includes the euro-area members).
W = pd.read_csv(ROOT / "data" / "processed" / "exports_invoicing_weights.csv", index_col=0)
W.index = W.index.astype(int)
YEAR = 2023  # latest year with broad invoicing coverage
# same colour per currency/economy as in 03_timeseries.py (matplotlib default order)
COLORS = {"USD": "#1f77b4", "CNY": "#ff7f0e", "EUR": "#2ca02c"}
NAMES = {"USD": "United States", "EUR": "Euro area", "CNY": "China"}

s = ld.load_share_data()

# --- (a) export shares, annual means of quarterly shares --------------------------
ex = s["exports_share"].copy()
ex["EA"] = ex["EA"] - ex["EA_intra"]           # extra-euro-area exports
years = ex.index.astype(str).str[:4].astype(int)
annual = ex[["USA", "EA", "CHN"]].groupby(years).mean()
annual = annual[(annual.index >= 1995) & (annual.index <= 2025)]
annual.columns = ["USD", "EUR", "CNY"]          # keyed by currency for colours
print(annual.loc[[2001, 2008, 2015, YEAR, 2025]].round(1))

# --- (b) third-country invoicing shares --------------------------------------------
inv = s["invoicing_share"]["Export"]
ISSUER = {"USD": {"USA"}, "EUR": EURO_AREA, "CNY": {"CHN"}}


def third_country_share(cur: str, excl_euro_area: bool) -> tuple[float, int]:
    """Export-weighted invoicing share of `cur` across reporters other than the issuer
    (and other than the euro-area members if `excl_euro_area`), in YEAR."""
    x = inv[cur].unstack("country")
    usd = inv["USD"].unstack("country")
    x.index = x.index.astype(str).astype(int); usd.index = usd.index.astype(str).astype(int)
    if cur == "CNY":                             # CNY missing but country reports invoicing data -> treat as 0, so the average isn't limited to CNY reporters
        x = x.where(x.notna() | usd.isna(), 0.0)
    # invoicing share and export share are annual data
    excluded = ISSUER[cur] | (EURO_AREA if excl_euro_area else set())
    v = x.loc[YEAR].drop(labels=[c for c in excluded if c in x.columns])
    w = W.loc[YEAR].reindex(v.index)
    ok = v.notna() & w.notna()
    # weighted average of invoicing share across third countries, weighted by their exports to the world
    return float((v[ok] * w[ok]).sum() / w[ok].sum()), int(ok.sum())


# main variant (plotted): euro-area members excluded for all three currencies;
# robustness: euro-area members included for USD and CNY (EUR always excludes them, as issuer)
shares, shares_incl_ea = {}, {}
print(f"Third-country export invoicing share, {YEAR} (%):")
print(f"{'':5}{'excl. EA':>14}{'incl. EA':>14}{'issuer exports':>16}")
for cur in ISSUER:
    (shares[cur], n), (shares_incl_ea[cur], n_incl) = (third_country_share(cur, True),
                                                       third_country_share(cur, False))
    print(f"{cur:5}{shares[cur]:8.1f} ({n:3d}){shares_incl_ea[cur]:8.1f} ({n_incl:3d})"
          f"{annual.loc[YEAR, cur]:16.1f}")

# Switzerland (Section 7 of the paper, presentation slide 11): USD share of invoicing
inv_all = s["invoicing_share"]
if "CHE" in inv_all.index.get_level_values("country"):
    che = inv_all.xs("CHE", level="country")
    che.index = che.index.astype(str).astype(int)
    ex_usd, im_usd = che[("Export", "USD")].dropna(), che[("Import", "USD")].dropna()
    print(f"Switzerland, USD invoicing share (%): exports {ex_usd.index[0]} {ex_usd.iloc[0]:.1f}, "
          f"{ex_usd.index[-1]} {ex_usd.iloc[-1]:.1f} | imports {im_usd.index[-1]} {im_usd.iloc[-1]:.1f}")

# --- plot ----------------------------------------------------------------------------
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.28})

for cur in ["USD", "EUR", "CNY"]:
    ax1.plot(annual.index, annual[cur], color=COLORS[cur], lw=2)
    y = annual[cur].iloc[-1]
    ax1.text(annual.index[-1] + 0.6, y, f"{NAMES[cur]}\n{y:.1f}%", va="center", fontsize=8.5, color="#1f1e1c")
ax1.set_title("(a) Share of world goods exports (%)", loc="left", fontsize=10, fontweight="bold")
ax1.set_xlim(1995, 2032)
ax1.set_xticks(range(1995, 2026, 5))
ax1.spines["bottom"].set_bounds(1995, 2025)
ax1.set_ylim(0, 17)
for side in ("top", "right"):
    ax1.spines[side].set_visible(False)
ax1.grid(axis="y", color="#e4e3df", lw=0.8)
ax1.tick_params(length=0)

def draw_invoicing_bars(ax: Axes, title: str) -> None:
    """Panel (b): issuer's export share vs the currency's invoicing share (also used for the slides)."""
    bw = 0.36
    for k, cur in enumerate(["USD", "EUR", "CNY"]):
        exp_share, inv_share = annual.loc[YEAR, cur], shares[cur]
        ax.bar(k - bw / 2 - 0.02, exp_share, bw, color=COLORS[cur], alpha=0.35)
        ax.bar(k + bw / 2 + 0.02, inv_share, bw, color=COLORS[cur])
        ax.text(k - bw / 2 - 0.02, exp_share + 1.2, f"{exp_share:.1f}", ha="center", fontsize=8.5)
        ax.text(k + bw / 2 + 0.02, inv_share + 1.2, f"{inv_share:.1f}", ha="center", fontsize=8.5, fontweight="bold")
        ratio = inv_share / exp_share
        # ratios below 1 need two decimals: 2.1 / 14.6 = 0.14 would otherwise show as 0.1
        ax.text(k, max(exp_share, inv_share) + 5.5, f"×{ratio:.1f}" if ratio >= 1 else f"×{ratio:.2f}",
                ha="center", fontsize=9, color="#52514e")
    ax.set_xticks(np.arange(3), ["USD / US", "EUR / euro area", "CNY / China"])
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
    ax.set_ylim(0, 85)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e4e3df", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.legend(handles=[Patch(color="#9a9994", alpha=0.35, label="Issuer's share of world exports"),
                       Patch(color="#5f5e5a", label="Currency's share in third-country export invoicing")],
              loc="upper right", frameon=False, fontsize=8)


draw_invoicing_bars(ax2, f"(b) Export share vs invoicing share, {YEAR} (%)")

fig.savefig(FIG_DIR / "trade_decoupling_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "trade_decoupling_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})   # for LaTeX

# Panel (b) on its own, for the presentation (presentation/presentation.tex in the paper repository)
fig_s, ax_s = plt.subplots(figsize=(6.2, 4.2))
draw_invoicing_bars(ax_s, f"Export share vs invoicing share, {YEAR} (%)")
fig_s.savefig(FIG_DIR / "trade_decoupling_slides.pdf", bbox_inches="tight", metadata={"CreationDate": None})
plt.close(fig_s)
fig.text(0.02, -0.04,
         "Sources: IMF IMTS (goods exports, USD; euro area = extra-euro-area exports; annual means of quarterly "
         "shares); Boz et al. (2025) ICPD 2.0.\nPanel (b): export-weighted share of each currency in the export "
         "invoicing of reporting economies other than the issuer and other than euro-area members "
         "(about half of their exports\nstay in the euro area and are invoiced in their own currency; China does not "
         f"report). Including euro-area members: USD {shares_incl_ea['USD']:.1f}%, CNY "
         f"{shares_incl_ea['CNY']:.1f}%. ×: ratio of invoicing share to export share.",
         fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG_DIR / "trade_decoupling.png", dpi=300, bbox_inches="tight")
print("saved", FIG_DIR / "trade_decoupling.png")
