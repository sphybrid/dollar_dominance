"""R2: trend and trend breaks of the USD share by function of money.

How many percentage points per year does the dollar lose (or gain) in each function, and
did that pace change after the financial crisis, after 2015 or after 2022?

    s_t = a + b·t + Σ_k [ c_k·D_k,t + d_k·D_k,t·(t - T_k) ] + u_t,    k = 1, 2, 3

  s_t     USD share in pp, quarterly, 2000Q1-latest
  t       time in years (2000Q1 = 2000.00, 2000Q2 = 2000.25, ...), so slopes are in pp p.a.
  D_k,t   1 from the break T_k on. Breaks are fixed by events, not chosen from the data, and
          match the periods of the overview heatmap (2001-08, 2008-15, 2015-latest):
            T_1 = 2009Q1  financial crisis (Lehman, Sep 2008); also the start of the euro crisis
            T_2 = 2016Q1  RMB in the SDR basket (2016)
            T_3 = 2022Q1  sanctions on Russia

All breaks are estimated jointly, so there are four segments with trends
  2000-2008: b    2009-2015: b + d1    2016-2021: b + d1 + d2    2022-latest: b + d1 + d2 + d3
d_k is the change in the trend at break k (t-test of d_k = 0 = test for a trend break at a
known date). Time in the interactions is measured from the break, so c_k is the jump in the
level at the break itself. Robustness: the continuous version without jumps (all c_k = 0),
in which the line only changes its slope at the breaks.

Series (all with enough observations; FX and IR derivatives turnover are triennial and
invoicing is annual with gaps, so they are not used), each reported and at constant
exchange rates:
  - COFER, USD share of allocated reserves
  - BIS international debt securities, amounts outstanding
  - BIS LBS cross-border bank claims (loans and deposits)
All three are stocks converted to USD, so the reported USD share rises mechanically when
the dollar appreciates. The constant-exchange-rate shares remove this valuation effect:
COFER from 04_valuation.py (variant (a)); the BIS series here with the same method, i.e.
EUR, JPY, GBP, CHF and CNY amounts revalued at the end-of-quarter exchange rates of the
latest quarter (pre-euro legacy currencies in the debt data with the EUR rate, as they are
fixed to the euro), other currencies (4-10% of the total) not revalued.
SWIFT (monthly) will be added once the series is extracted.

Standard errors: Newey-West (HAC), 4 lags as in R1. Shares are very persistent, so even
HAC p-values are optimistic; read the trends as descriptive.

Reads data/processed/ (01_download.py) and data/processed/reserves_share_constfx.csv
(04_valuation.py).
Output: results/r2_trend_table.{html,csv} (Word), results/r2_trend_regression.txt,
        results/r2_trend_estimates.csv (estimates with standard errors, for the LaTeX table),
        figures/r2_trend.png (with notes) and figures/r2_trend_paper.{png,pdf}.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
FIG_DIR, RES_DIR = ROOT / "figures", ROOT / "results"
START = "2000Q1"
# first quarter of each new regime (see docstring); segments run from one break to the next
BREAKS = {2009.0: "2009", 2016.0: "2016", 2022.0: "2022"}
NW_LAGS = 4
USD_COLOR, NOTE_COLOR = "C0", "#52514e"   # USD colour as in 03_timeseries.py

# --- data: USD share in pp, quarterly ------------------------------------------------
s = ld.load_share_data()
constfx = pd.read_csv(ROOT / "data" / "processed" / "reserves_share_constfx.csv",
                      header=[0, 1], index_col=0)
processed = ld.load_processed_data()
rates = processed["fx_rates"].set_index("date").astype(float)


def usd_share_constfx(name: str) -> pd.Series:
    """USD share (%) of a BIS stock at the exchange rates of its latest quarter.

    Amounts are in USD mn; a currency's amount in its own units is V·X (X = units per USD),
    so at base rates it is worth V·X_t / X_base USD. USD needs no adjustment; currencies
    without a separate column ("other" = Total minus named) are kept at their USD value."""
    df = processed[name].set_index("date").astype(float)
    df = df.loc[df.index.isin(rates.index)]
    named = [c for c in df.columns if c not in ("Total", "USD")]
    fx = rates.reindex(df.index)[[("EUR" if c == "EUR_legacy" else c) for c in named]]
    fx.columns = named
    base = df.index[-1]
    adj = df[named] * fx / fx.loc[base]
    other = df["Total"] - df[["USD"] + named].sum(axis=1)
    total_adj = df["USD"] + adj.sum(axis=1) + other
    assert adj.notna().all().all(), f"{name}: exchange rate missing"
    out = df["USD"] / total_adj * 100
    assert abs(out[base] - df.loc[base, "USD"] / df.loc[base, "Total"] * 100) < 1e-9
    return out


SERIES = {
    "Reserves (COFER), reported": s["reserves_share"]["USD"],
    "Reserves (COFER), constant exchange rates": constfx[("constfx_a", "USD")],
    "International debt securities (BIS), reported": s["debt_share"]["USD"],
    "International debt securities (BIS), constant exchange rates": usd_share_constfx("debt"),
    "Cross-border bank claims (BIS LBS), reported": s["deposits_share"]["USD"],
    "Cross-border bank claims (BIS LBS), constant exchange rates": usd_share_constfx("deposits"),
}


def to_years(index) -> pd.Index:
    """'2016Q1' -> 2016.00, '2016Q2' -> 2016.25, ..."""
    p = pd.PeriodIndex(index, freq="Q")
    return pd.Index(p.year + (p.quarter - 1) / 4, name="t")


def design(t: pd.Index, jumps: bool = True) -> pd.DataFrame:
    """Regressors of the trend model with breaks (see module docstring)."""
    t = np.asarray(t, dtype=float)
    first = min(BREAKS)
    X = {"const": np.ones_like(t), "t": t - first}   # centred at the first break (a = level there)
    for k, T in enumerate(BREAKS, start=1):
        D = (t >= T).astype(float)
        if jumps:
            X[f"c{k}"] = D
        X[f"d{k}"] = D * (t - T)
    return pd.DataFrame(X)


def fit(y: pd.Series, jumps: bool = True):
    y = y.astype(float).dropna().loc[START:]
    t = to_years(y.index)
    X = design(t, jumps)
    res = sm.OLS(y.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
    return res, y, t


def slope(res, terms: list[str]) -> tuple[float, float, float]:
    """Sum of coefficients (e.g. b + d1) with its HAC standard error and p-value."""
    r = np.zeros(len(res.params))
    for name in terms:
        r[list(res.params.index).index(name)] = 1
    tt = res.t_test(r)
    return float(tt.effect[0]), float(tt.sd[0][0]), float(tt.pvalue)


# segment label -> coefficients that add up to its trend, e.g. "2009–2015": ["t", "d1"]
_starts = [int(START[:4])] + [int(T) for T in BREAKS]
_ends = [str(int(T) - 1) for T in BREAKS] + ["latest"]
SEGMENTS = {f"{a}–{e}": ["t"] + [f"d{j}" for j in range(1, k + 1)]
            for k, (a, e) in enumerate(zip(_starts, _ends))}

rows, fits, text, estimates = {}, {}, [], []
print(f"\nR2: trend model with breaks in {', '.join(BREAKS.values())}, {START}-latest, "
      f"Newey-West SE ({NW_LAGS} lags), pp p.a.\n")
for name, series in SERIES.items():
    res, y, t = fit(series)
    res_c, _, _ = fit(series, jumps=False)
    fits[name] = (res, y, t)
    col = {}
    for seg, terms in SEGMENTS.items():
        b, se, p = slope(res, terms)
        col[f"Trend {seg}"], col[f"p-value, trend {seg}"] = b, p
        estimates.append(dict(series=name, stat=f"Trend {seg}", estimate=b, se=se, pvalue=p))
    for k, yr in enumerate(BREAKS.values(), start=1):
        col[f"Change in trend {yr}"] = res.params[f"d{k}"]
        col[f"p-value, change {yr}"] = res.pvalues[f"d{k}"]
        col[f"Jump in level {yr} (pp)"] = res.params[f"c{k}"]
        for stat, term in [(f"Change in trend {yr}", f"d{k}"), (f"Jump in level {yr}", f"c{k}")]:
            estimates.append(dict(series=name, stat=stat, estimate=res.params[term],
                                  se=res.bse[term], pvalue=res.pvalues[term]))
    col["Observations"] = int(res.nobs)
    estimates.append(dict(series=name, stat="Observations", estimate=int(res.nobs), se=None, pvalue=None))
    rows[name] = col

    cont = [slope(res_c, terms)[0] for terms in SEGMENTS.values()]
    print(f"{name}  ({y.index[0]}-{y.index[-1]}, N = {int(res.nobs)})")
    for seg in SEGMENTS:
        print(f"  trend {seg:12} {col[f'Trend {seg}']:+6.2f}  (p = {col[f'p-value, trend {seg}']:.3f})")
    for yr in BREAKS.values():
        print(f"  break {yr}: change in trend {col[f'Change in trend {yr}']:+6.2f} "
              f"(p = {col[f'p-value, change {yr}']:.3f}), jump {col[f'Jump in level {yr} (pp)']:+6.2f} pp")
    print("  robustness, no jumps: trends " + " / ".join(f"{c:+.2f}" for c in cont) + "\n")
    text.append(f"{name}\n\nMain model (with jumps)\n{res.summary().as_text()}\n\n"
                f"Robustness: continuous model (no jumps)\n{res_c.summary().as_text()}\n\n")

RES_DIR.mkdir(exist_ok=True)
# long table with standard errors, for the LaTeX table body written by 17_export_overleaf.py
pd.DataFrame(estimates).to_csv(RES_DIR / "r2_trend_estimates.csv", index=False)
(RES_DIR / "r2_trend_regression.txt").write_text(
    "R2: s_t = a + b·t + sum_k [c_k·D_k + d_k·D_k·(t - T_k)] + u_t, breaks T_k = "
    + ", ".join(f"{v}Q1" for v in BREAKS.values()) + "\n"
    f"t in years minus {int(min(BREAKS))} (const = level at {int(min(BREAKS))}Q1); "
    f"Newey-West SE, {NW_LAGS} lags\n"
    "Regressors: t = b, c_k = jumps, d_k = changes in trend\n\n" + "\n".join(text))

# --- Word table: rows = statistics, columns = series ---------------------------------
table = pd.DataFrame(rows)
table.columns = ["Reserves,\nreported", "Reserves,\nconst. FX", "Debt sec.,\nreported", "Debt sec.,\nconst. FX",
                 "Bank claims,\nreported", "Bank claims,\nconst. FX"]
p_rows = [r for r in table.index if r.startswith("p-value")]
ld.save_table(
    table, "r2_trend_table",
    title="Table R2: Trend of the USD share by function, percentage points per year",
    note=(f"Own calculations. Quarterly, {START}–latest. Trend model with breaks s = a + b·t + Σₖ [cₖ·Dₖ + dₖ·Dₖ·(t − Tₖ)], "
          "Dₖ = 1 from the break Tₖ on: 2009Q1 (financial crisis), 2016Q1 (renminbi in the SDR basket), "
          "2022Q1 (sanctions on Russia). Trends: b, b + d₁, b + d₁ + d₂, b + d₁ + d₂ + d₃; changes in "
          "trend: dₖ; jumps in level: cₖ. p-values from Newey-West standard errors "
          f"({NW_LAGS} lags). Reserves at constant exchange rates: COFER revalued at the exchange rates "
          "of the latest quarter (other currencies not revalued); international debt securities and "
          "cross-border bank claims likewise (EUR, JPY, GBP, CHF, CNY revalued). Sources: IMF COFER; "
          "BIS International Debt Securities, Locational Banking Statistics and exchange rates."),
    indented=p_rows,
    decimals={**{r: 2 for r in table.index}, **{r: 3 for r in p_rows}, "Observations": 0},
)

# --- figure: data and fitted segments --------------------------------------------------
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9,
                     "pdf.fonttype": 42})            # TrueType fonts in the PDF (not Type 3)
fig, axes = plt.subplots(3, 2, figsize=(11, 10), sharex=True)
for ax, (name, (res, y, t)) in zip(axes.flat, fits.items()):
    ax.plot(t, y.values, color=USD_COLOR, lw=1.2, alpha=0.45)
    fitted = pd.Series(res.fittedvalues.values, index=t)
    edges = [t.min()] + list(BREAKS) + [t.max() + 1]
    for lo, hi in zip(edges[:-1], edges[1:]):
        seg = fitted[(fitted.index >= lo) & (fitted.index < hi)]
        ax.plot(seg.index, seg.values, color=USD_COLOR, lw=2.2)
    for T in BREAKS:
        ax.axvline(T, color="#9a9994", lw=0.8, ls="--")
    r = rows[name]
    label = "\n".join(f"{seg}: {r[f'Trend {seg}']:+.2f} pp p.a." for seg in SEGMENTS)
    # label in the corner with the most free space: gap between the data in the left/right
    # third and the top/bottom of the panel (data scaled to 0-1)
    z = (y - y.min()) / (y.max() - y.min())
    n3 = len(z) // 3
    gaps = {(0.02, 0.96, "left", "top"): 1 - z.iloc[:n3].max(),
            (0.98, 0.96, "right", "top"): 1 - z.iloc[-n3:].max(),
            (0.02, 0.04, "left", "bottom"): z.iloc[:n3].min(),
            (0.98, 0.04, "right", "bottom"): z.iloc[-n3:].min()}
    x_lab, y_lab, ha, va = max(gaps, key=lambda k: gaps[k])
    ax.text(x_lab, y_lab, label, transform=ax.transAxes, ha=ha, va=va, fontsize=8,
            color=NOTE_COLOR, zorder=5,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=2))
    ax.set_title(name, loc="left", fontsize=10, fontweight="bold")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e4e3df", lw=0.8)
    ax.tick_params(length=0)
for ax in axes[:, 0]:
    ax.set_ylabel("USD share (%)")
fig.tight_layout()
fig.savefig(FIG_DIR / "r2_trend_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "r2_trend_paper.pdf", bbox_inches="tight",
            metadata={"CreationDate": None})   # vector, for LaTeX
fig.text(0.01, -0.02,
         f"Quarterly, {START}–latest. Thin line: USD share; thick lines: fitted trend model with breaks in "
         "2009Q1 (financial crisis), 2016Q1 and 2022Q1 (dashed).\nRight: at constant exchange rates of the latest quarter "
         "(EUR, JPY, GBP, CHF, CNY revalued; other currencies not). Sources: IMF COFER; BIS international "
         "debt securities,\nlocational banking statistics, exchange rates.",
         fontsize=7.5, color=NOTE_COLOR, va="top")
fig.savefig(FIG_DIR / "r2_trend.png", dpi=300, bbox_inches="tight")
print("saved", FIG_DIR / "r2_trend.png")


# =============================================================================================
# SWIFT: USD share of global payments (monthly) -- the "months" part of R2
# =============================================================================================
# Data: SWIFT RMB Tracker / Global Currency Tracker, global ranking by value, extracted from
# the archived monthly reports (inputs/swift_rankings.csv; how it was built: ../SWIFT/scripts).
# SWIFT changed what it counts, so levels are comparable only within a method period:
#   B  Jan 2014 - Feb 2023   MT 103 / MT 202
#   T  Mar - Jun 2023        transition to ISO 20022 (excluded)
#   C  from Jul 2023         MT 103 / MT 202 and ISO 20022 equivalent (USD ~4 pp higher)
# Model (t in years, monthly): same breaks as above (2016, 2022) plus a separate level and trend
# for period C, so the method change is absorbed by c_C and not read as a trend break:
#   s_t = a + b·t + c1·D16 + d1·D16·(t-2016) + c2·D22 + d2·D22·(t-2022) + cC·C + dC·C·(t-2023.5) + u_t
# Trends: 2014-2015 b; 2016-2021 b+d1; 2022-Feb 2023 b+d1+d2; Jul 2023-latest b+d1+d2+dC.
# Newey-West standard errors, 12 lags (monthly). Earlier months (2012-2013, method A) not used.
SW_LAGS = 12
SW_C_START = 2023.5                                    # July 2023
sw = pd.read_csv(ROOT / "inputs" / "swift_rankings.csv")
sw = sw[(sw["kind"] == "global") & (sw["currency"] == "USD") & sw["method"].str[0].isin(["B", "C"])].copy()
sw["t"] = sw["month"].str[:4].astype(int) + (sw["month"].str[5:7].astype(int) - 1) / 12
sw["C"] = (sw["method"].str[0] == "C").astype(float)
sw = sw.sort_values("t").reset_index(drop=True)
tt = sw["t"].to_numpy()
Xs = pd.DataFrame({"const": 1.0, "t": tt - 2016,
                   "c1": (tt >= 2016).astype(float), "d1": (tt >= 2016) * (tt - 2016),
                   "c2": (tt >= 2022).astype(float), "d2": (tt >= 2022) * (tt - 2022),
                   "cC": sw["C"], "dC": sw["C"] * (tt - SW_C_START)})
res_sw = sm.OLS(sw["share"].to_numpy(), Xs).fit(cov_type="HAC", cov_kwds={"maxlags": SW_LAGS})
SW_SEGMENTS = {"2014–2015": ["t"], "2016–2021": ["t", "d1"], "2022–Feb 2023": ["t", "d1", "d2"],
               "Jul 2023–latest": ["t", "d1", "d2", "dC"]}
sw_rows, sw_est = {}, []
for seg, terms in SW_SEGMENTS.items():
    b, se, p = slope(res_sw, terms)
    sw_rows[f"Trend {seg}"], sw_rows[f"p-value, trend {seg}"] = b, p
    sw_est.append(dict(stat=f"Trend {seg}", estimate=b, se=se, pvalue=p))
for label, term in [("Change in trend 2016", "d1"), ("Change in trend 2022", "d2"),
                    ("Level shift at method change, Jul 2023 (pp)", "cC")]:
    sw_rows[label] = res_sw.params[term]
    sw_rows[f"p-value, {label.split(',')[0].lower()}"] = res_sw.pvalues[term]
    sw_est.append(dict(stat=label, estimate=res_sw.params[term], se=res_sw.bse[term], pvalue=res_sw.pvalues[term]))
sw_rows["Months (B / C)"] = f"{int((sw['C'] == 0).sum())} / {int(sw['C'].sum())}"
sw_est.append(dict(stat="Observations", estimate=int(res_sw.nobs), se=None, pvalue=None))
pd.DataFrame(sw_est).to_csv(RES_DIR / "r2_swift_estimates.csv", index=False)
(RES_DIR / "r2_swift_regression.txt").write_text(
    "R2 SWIFT: USD share of global payments (monthly), trend model with breaks 2016, 2022 and a\n"
    "separate level and trend for SWIFT method period C (from Jul 2023); Newey-West SE, 12 lags\n"
    f"Months: {sw['month'].iloc[0]}-{sw['month'].iloc[-1]}, N = {int(res_sw.nobs)}\n\n" + res_sw.summary().as_text())
print(f"\nSWIFT (global USD share, monthly, N = {int(res_sw.nobs)}):")
for seg in SW_SEGMENTS:
    print(f"  trend {seg:16} {sw_rows[f'Trend {seg}']:+6.2f} pp p.a. (p = {sw_rows[f'p-value, trend {seg}']:.3f})")
print(f"  level shift at method change {res_sw.params['cC']:+.2f} pp (p = {res_sw.pvalues['cC']:.3f})")

sw_table = pd.DataFrame({"USD share of global payments (SWIFT)": {
    k: (float(v) if not isinstance(v, str) else np.nan) for k, v in sw_rows.items() if k != "Months (B / C)"}})
sw_table.loc["Observations (months)"] = int(res_sw.nobs)
sw_p = [r for r in sw_table.index if r.startswith("p-value")]
ld.save_table(
    sw_table, "r2_swift_table",
    title="Table R2 (SWIFT): Trend of the USD share of global payments, percentage points per year",
    note=(f"Own calculations. Monthly, {sw['month'].iloc[0]}–{sw['month'].iloc[-1]}; global ranking by value "
          "(customer and institutional payments). SWIFT method periods: Jan 2014–Feb 2023 (MT 103/202) and "
          "from Jul 2023 (incl. ISO 20022 equivalent messages); the transition Mar–Jun 2023 and the "
          "non-comparable 2012–2013 data are excluded. Breaks in 2016 and 2022 as for the other series; "
          "period C has its own level and trend, so the method change is not read as a trend break. "
          f"p-values from Newey-West standard errors ({SW_LAGS} lags). Sources: SWIFT RMB Tracker and "
          "Global Currency Tracker (monthly reports), retrieved via the Internet Archive."),
    indented=sw_p,
    decimals={**{r: 2 for r in sw_table.index}, **{r: 3 for r in sw_p}, "Observations (months)": 0},
)

# figure: data by method period and fitted segments
fig, ax = plt.subplots(figsize=(8, 4))
for per, style in [("B", dict(color=USD_COLOR, alpha=0.5)), ("C", dict(color="#ff7f0e", alpha=0.6))]:
    m = sw["method"].str[0] == per
    ax.plot(sw.loc[m, "t"], sw.loc[m, "share"], "o", ms=2.5, **style,
            label="Jan 2014–Feb 2023 (MT 103/202)" if per == "B" else "From Jul 2023 (incl. ISO 20022)")
fit_sw = pd.Series(res_sw.fittedvalues.to_numpy(), index=tt)
for lo, hi in [(2014, 2016), (2016, 2022), (2022, 2023.2), (SW_C_START, tt.max() + 0.1)]:
    seg = fit_sw[(fit_sw.index >= lo) & (fit_sw.index < hi)]
    ax.plot(seg.index, seg.values, color="#1f1e1c", lw=1.8)
ax.axvspan(2023 + 2 / 12, SW_C_START, color="#e4e3df", lw=0)
ax.text(2023 + 4 / 12, ax.get_ylim()[0] + 0.3, "transition", rotation=90, fontsize=7, color=NOTE_COLOR, va="bottom")
for T in (2016, 2022):
    ax.axvline(T, color="#9a9994", lw=0.8, ls="--")
label = "\n".join(f"{s}: {sw_rows[f'Trend {s}']:+.2f} pp p.a." for s in SW_SEGMENTS)
ax.text(0.02, 0.96, label, transform=ax.transAxes, va="top", fontsize=8, color=NOTE_COLOR)
ax.set_ylabel("USD share of global payments (%)")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(axis="y", color="#e4e3df", lw=0.8)
ax.legend(frameon=False, fontsize=8, loc="upper center")
fig.tight_layout()
fig.savefig(FIG_DIR / "r2_swift_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "r2_swift_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.text(0.01, -0.02, "Monthly. Lines: fitted trend model with breaks in 2016 and 2022 and a separate level and "
         "trend from Jul 2023 (SWIFT method change);\nshaded: transition Mar–Jun 2023 (excluded). Source: SWIFT "
         "RMB Tracker / Global Currency Tracker, global ranking by value.", fontsize=7.5, color=NOTE_COLOR, va="top")
fig.savefig(FIG_DIR / "r2_swift.png", dpi=300, bbox_inches="tight")
print("saved", FIG_DIR / "r2_swift.png")
