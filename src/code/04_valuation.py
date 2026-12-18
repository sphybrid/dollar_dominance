"""Valuation-adjusted (constant exchange rate) currency shares of FX reserves.

COFER reports holdings in USD, so a currency's share moves when its exchange rate
against the USD moves, even if central banks do not change their holdings. Each
currency's holdings are therefore revalued at the exchange rates of one base quarter:

    V*_i,t = V_i,t * X_i,t / X_i,base      (X = units of currency i per USD, end of quarter)

USD holdings need no adjustment. "Other currencies" (OTHC) have no exchange rate of
their own, because the IMF does not publish their composition. Two variants:
  (a) OTHC unadjusted: kept at its reported USD value (main result)
  (b) OTHC proxy: revalued with an equal-weighted (geometric mean) basket of KRW, SGD,
      SEK, NOK, DKK, HKD, NZD against the USD (robustness check; the basket is an assumption)
AUD and CAD are reported separately only from 2012Q4 and CNY from 2016Q4. Before that
they are part of OTHC and are treated like it.
"""
import XX_load_data as ld
import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42   # TrueType fonts in PDFs (for LaTeX)
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
import statsmodels.api as sm

processed_data = ld.load_processed_data()

ROOT = Path(__file__).parents[2]
FIG_DIR = ROOT / "figures"

# COFER currencies that are revalued with their own exchange rate (USD needs none)
NAMED = ["EUR", "JPY", "GBP", "CHF", "CAD", "AUD", "CNY"]
# assumed proxy basket for OTHC in variant (b), see 01_download.py
OTHC_BASKET = ["KRW", "SGD", "SEK", "NOK", "DKK", "HKD", "NZD"]

# same colours as in 03_timeseries.py
CURRENCY_COLORS = {"USD": "C0", "CNY": "C1", "EUR": "C2", "JPY": "C3",
                   "CHF": "C4", "GBP": "C5", "KRW": "C6"}
NOTE_COLOR = "#52514e"


def adjust_shares(reserves: pd.DataFrame, rates: pd.DataFrame, base: str,
                  othc_proxy: bool) -> pd.DataFrame:
    """Currency shares (% of allocated reserves) at the exchange rates of `base`.

    reserves: COFER holdings in USD mn, one column per currency plus "Total".
    rates: end-of-quarter exchange rates, units of currency per USD.
    othc_proxy: False = variant (a), OTHC unadjusted; True = variant (b), OTHC
        revalued with the geometric mean of the OTHC_BASKET exchange rates.
    """
    values = reserves.drop(columns="Total")
    adj = values.copy()
    adj[NAMED] = values[NAMED] * (rates[NAMED] / rates.loc[base, NAMED])
    if othc_proxy:
        rel = np.log(rates[OTHC_BASKET] / rates.loc[base, OTHC_BASKET])
        adj["OTHC"] = values["OTHC"] * np.exp(rel.mean(axis=1))
    # a missing exchange rate would silently drop a currency from the total
    assert adj.notna().eq(values.notna()).all().all(), "exchange rate missing for a reported holding"
    return adj.div(adj.sum(axis=1, min_count=1), axis=0) * 100


reserves = processed_data["reserves"].set_index("date").astype(float)
rates = processed_data["fx_rates"].set_index("date").astype(float).reindex(reserves.index)

# base quarter: latest quarter with COFER data and all exchange rates, so the adjusted
# shares equal the reported ones today and differ further back in time
complete = rates[NAMED + OTHC_BASKET].notna().all(axis=1)
BASE = complete[complete].index[-1]

shares = pd.concat({
    "reported": reserves.drop(columns="Total").div(reserves["Total"], axis=0) * 100,
    "constfx_a": adjust_shares(reserves, rates, BASE, othc_proxy=False),
    "constfx_b": adjust_shares(reserves, rates, BASE, othc_proxy=True),
}, axis=1, names=["measure", "currency"])
shares.to_csv(ROOT / "data" / "processed" / "reserves_share_constfx.csv")

pd.set_option("display.width", 200)
print(f"Base quarter: {BASE}")
print(shares.loc[["1999Q4", "2008Q2", "2014Q4", "2021Q4", BASE],
                 (slice(None), ["USD", "EUR", "JPY", "CNY"])].round(1))
# robustness to the base quarter (variant a), quoted in the valuation backup of presentation_v2
for b in [BASE, "2015Q4", "2001Q4"]:
    usd = adjust_shares(reserves, rates, b, othc_proxy=False)["USD"]
    print(f"  USD share change at the rates of {b}: 2015Q4-{BASE} {usd[BASE] - usd['2015Q4']:+.1f} pp, "
          f"2001Q4-{BASE} {usd[BASE] - usd['2001Q4']:+.1f} pp")


# --- Plot: reported vs constant exchange rates, one panel per currency ---------------
def to_dates(idx):
    return pd.PeriodIndex(idx.astype(str), freq="Q").to_timestamp()


def plot_constant_fx(shares, base, currencies=("USD", "EUR", "JPY", "GBP", "CHF", "CNY")):
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True)
    dates = to_dates(shares.index)
    for ax, cur in zip(axes.flat, currencies):
        color = CURRENCY_COLORS[cur]
        ax.plot(dates, shares[("reported", cur)], color="#9a9994", linewidth=1.2)
        ax.plot(dates, shares[("constfx_a", cur)], color=color, linewidth=1.8)
        ax.plot(dates, shares[("constfx_b", cur)], color=color, linewidth=1.2, linestyle="--")
        ax.set_title(cur, loc="left", fontsize=11, fontweight="bold")
        ax.grid(True)
        ax.xaxis.set_major_locator(mdates.YearLocator(5))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.xaxis.set_minor_locator(mdates.YearLocator(1))
    for ax in axes[:, 0]:
        ax.set_ylabel("Share (%)")
    handles = [Line2D([], [], color="#9a9994", linewidth=1.2),
               Line2D([], [], color="black", linewidth=1.8),
               Line2D([], [], color="black", linewidth=1.2, linestyle="--")]
    fig.legend(handles, ["Reported (current exchange rates)",
                         "Constant exchange rates (a): OTHC unadjusted",
                         "Constant exchange rates (b): OTHC via proxy basket"],
               loc="upper left", bbox_to_anchor=(0.02, 0.95), ncol=3, frameon=False)
    title = fig.suptitle("Currency shares of FX reserves at constant exchange rates",
                 x=0.02, ha="left", fontsize=13, fontweight="bold")
    plt.tight_layout(rect=(0, 0, 1, 0.91))
    note = fig.text(0.02, -0.01,
             f"Source: IMF COFER (share of allocated reserves); BIS end-of-quarter exchange rates. "
             f"Holdings revalued at the exchange rates of {base}, so adjusted and reported shares "
             f"coincide in {base}.\n"
             "(a) leaves \"other currencies\" (OTHC) at their reported USD value; (b) revalues "
             "them with an equal-weighted basket of KRW, SGD, SEK, NOK, DKK, HKD and NZD, an "
             "assumption since the IMF\ndoes not publish OTHC's composition. AUD and CAD are "
             "reported separately from 2012Q4, CNY from 2016Q4; before that they are part of OTHC.",
             fontsize=8, color=NOTE_COLOR, va="top", linespacing=1.5)
    fig.savefig(FIG_DIR / "reserves_constfx.png", dpi=300, bbox_inches="tight")
    # paper version: title and notes go into the LaTeX caption and notes
    title.set_visible(False); note.set_visible(False)
    fig.savefig(FIG_DIR / "reserves_constfx_paper.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / "reserves_constfx_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


plot_constant_fx(shares, BASE)


# --- R1: How strongly do exchange rates drive the reserve share? --------------------
# By how many percentage points does the measured USD share change when the dollar
# appreciates by 1%?
#     Δs_USD,t = a + b · Δlog DXY_t + u_t
# Quarterly 2000Q1-2026, COFER (reported USD share, pp) and the FRED Nominal Broad Dollar
# Index (end of quarter, spliced, see 01_download.py). Δlog DXY in percent (100 · Δlog),
# so b is in pp per 1% dollar appreciation. Newey-West (HAC) standard errors, 4 lags
# (rule of thumb floor(4 · (T/100)^(2/9)) = 4 for T ≈ 105).
NW_LAGS = 4
dxy = processed_data["dxy"].set_index("date")["DXY"].astype(float)

reg = pd.DataFrame({
    "d_s_usd": shares[("reported", "USD")].diff(),
    "d_s_usd_constfx": shares[("constfx_a", "USD")].diff(),
    "dlog_dxy": 100 * np.log(dxy).diff().reindex(shares.index),
}).loc["2000Q1":].dropna()


def run_r1(y: str, data: pd.DataFrame = reg):
    X = sm.add_constant(data[["dlog_dxy"]])
    return sm.OLS(data[y], X).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})


r1 = run_r1("d_s_usd")
# Same regression on the USD share at constant exchange rates: no valuation effect left,
# so b measures how central banks' *holdings* react to dollar moves (e.g. selling USD
# to support their own currency when the dollar strengthens). Not a placebo: b < 0.
r1_quantity = run_r1("d_s_usd_constfx")

b, se, r2 = r1.params["dlog_dxy"], r1.bse["dlog_dxy"], r1.rsquared
b_q = r1_quantity.params["dlog_dxy"]
print(f"\nR1: Δs_USD = a + b·Δlog DXY, {reg.index[0]}-{reg.index[-1]}, N = {int(r1.nobs)}, "
      f"Newey-West SE ({NW_LAGS} lags)")
print(f"  b = {b:.3f} pp per 1% dollar appreciation (SE {se:.3f}, p = {r1.pvalues['dlog_dxy']:.3g}), "
      f"R² = {r2:.2f}")
print(f"  -> {100 * r2:.0f}% of the quarterly fluctuations of the USD share are explained by "
      f"dollar movements.")
print(f"  Holdings response (USD share at constant exchange rates): b = {b_q:.3f} "
      f"(SE {r1_quantity.bse['dlog_dxy']:.3f}), R² = {r1_quantity.rsquared:.2f}")
# rough benchmark: if all other currencies moved 1:1 with the index, a 1% dollar
# appreciation would raise the USD share by s·(1-s) pp (s = average USD share)
s_avg = shares[("reported", "USD")].loc["2000Q1":].mean() / 100
print(f"  -> pure valuation effect = {b:.3f} - ({b_q:.3f}) = {b - b_q:.3f} pp per 1% "
      f"(benchmark s·(1-s) = {s_avg:.2f}·{1 - s_avg:.2f} = {s_avg * (1 - s_avg):.2f})")

# 2026Q1: how much of the change in the USD share was a valuation effect?
Q = "2026Q1"
if Q in reg.index:
    actual = reg.loc[Q, "d_s_usd"]
    fitted_valuation = b * reg.loc[Q, "dlog_dxy"]                 # regression-implied
    direct_valuation = actual - reg.loc[Q, "d_s_usd_constfx"]     # from the revaluation above
    print(f"\n{Q}: Δs_USD = {actual:+.2f} pp, Δlog DXY = {reg.loc[Q, 'dlog_dxy']:+.2f}%")
    print(f"  valuation effect, regression (b·Δlog DXY):       {fitted_valuation:+.2f} pp "
          f"({100 * fitted_valuation / actual:.0f}% of the change)")
    print(f"  valuation effect, constant-exchange-rate shares: {direct_valuation:+.2f} pp "
          f"({100 * direct_valuation / actual:.0f}% of the change)")

results_dir = ROOT / "results"
results_dir.mkdir(exist_ok=True)
(results_dir / "r1_dxy_regression.txt").write_text(
    "R1: Δs_USD,t = a + b·Δlog DXY_t + u_t (Newey-West SE, 4 lags)\n\n"
    + r1.summary().as_text()
    + "\n\nHoldings response: USD share at constant exchange rates (variant a)\n\n"
    + r1_quantity.summary().as_text())


def plot_r1_scatter(reg, fit, highlight="2026Q1"):
    """Scatter of Δs_USD on Δlog DXY with the OLS line; one point per quarter."""
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    ax.axhline(0, color="#9a9994", linewidth=0.8)
    ax.axvline(0, color="#9a9994", linewidth=0.8)
    ax.scatter(reg["dlog_dxy"], reg["d_s_usd"], s=22, color=CURRENCY_COLORS["USD"],
               alpha=0.7, edgecolor="white", linewidth=0.5)
    x = np.linspace(reg["dlog_dxy"].min(), reg["dlog_dxy"].max(), 100)
    a_hat, b_hat = fit.params["const"], fit.params["dlog_dxy"]
    ax.plot(x, a_hat + b_hat * x, color="black", linewidth=1.5)
    if highlight in reg.index:
        hx, hy = reg.loc[highlight, ["dlog_dxy", "d_s_usd"]]
        ax.scatter([hx], [hy], s=60, facecolor="none", edgecolor="black", linewidth=1.5)
        ax.annotate(highlight, (hx, hy), xytext=(8, 6), textcoords="offset points", fontsize=9)
    ax.text(0.03, 0.97,
            f"Δs = {a_hat:.2f} + {b_hat:.3f}·Δlog DXY\n"
            f"Newey-West SE(b) = {fit.bse['dlog_dxy']:.3f},  R² = {fit.rsquared:.2f},  "
            f"N = {int(fit.nobs)}",
            transform=ax.transAxes, va="top", fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "#d0cfca", "boxstyle": "round,pad=0.4"})
    ax.set_xlabel("Change in broad dollar index, Δlog DXY (%)")
    ax.set_ylabel("Change in USD share of reserves (pp)")
    ax.grid(True, alpha=0.5)
    title = fig.suptitle("Dollar movements and the measured USD reserve share",
                 x=0.02, ha="left", fontsize=13, fontweight="bold")
    ax.set_title(f"Quarterly changes, {reg.index[0]}–{reg.index[-1]}",
                 loc="left", fontsize=10, color=NOTE_COLOR)
    plt.tight_layout()
    note = fig.text(0.02, -0.01,
             "Source: IMF COFER (USD share of allocated reserves); FRED Nominal Broad U.S. Dollar "
             "Index (DTWEXBGS, before 2006\nspliced with DTWEXB), end of quarter. Positive Δlog DXY "
             "= dollar appreciation. Line: OLS fit.",
             fontsize=8, color=NOTE_COLOR, va="top", linespacing=1.5)
    fig.savefig(FIG_DIR / "r1_scatter.png", dpi=300, bbox_inches="tight")
    # paper version: title and notes go into the LaTeX caption and notes
    title.set_visible(False); note.set_visible(False)
    fig.savefig(FIG_DIR / "r1_scatter_paper.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / "r1_scatter_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)


plot_r1_scatter(reg, r1)
