"""R6 and R6b: the Swiss franc as a safe haven, and exchange-rate pass-through.

R6 - safe-haven behaviour of CHF and USD: does the currency appreciate when market stress rises,
and has this changed since 2025?
    dlog FX_j,t = a_j + b_j*dVIX_t + c_j*(dVIX_t x D_t^{2025+}) + u_j,t
- Weekly data 2000-2026 for USD (broad index), CHF and JPY (trade-weighted); Newey-West SE.
- Numbers for the text: b_j (safe-haven effect) and c_j (change since 2025).
- Figure: rolling b_j (1-year window) for USD and CHF.

R6b - pass-through of the franc's exchange rate to Swiss import prices:
    dlog P_t^Import = a + sum_{k=0..K} beta_k * dlog NEER^CHF_{t-k} + u_t,   K = 4
- Quarterly 2003Q4-2026Q3 (BFS import price index via Eurostat STS - the BFS has no API;
  BIS nominal effective exchange rate); Newey-West SE.
- Columns: (1) industry total, (2) + Brent oil price in USD, (3) manufactured goods.
- Number for the text: "a 10% appreciation lowers import prices by x% after one year"
  (x = -10 x sum of beta_0..beta_4).
- Figure: cumulative pass-through by quarter.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
RAW, RES, FIG = ROOT / "data" / "raw", ROOT / "results", ROOT / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})
NW_LAGS = 8          # weekly data, ~1,400 weeks: floor(4 (T/100)^(2/9)) = 7, rounded up
BREAK = "2025-01-01"
COLORS = {"USD": "#1f77b4", "CHF": "#9467bd", "JPY": "#d62728"}

# =============================================================================================
# R6: weekly safe-haven regressions
# =============================================================================================
# USD: Fed nominal broad dollar index (DTWEXBGS, before 2006 spliced with DTWEXB, as in R1);
# CHF, JPY: BIS nominal effective exchange rates (broad); all: + = appreciation.
# Weekly = last observation of each week (Friday); dlog in %, dVIX in index points.
fred = lambda f, c: pd.read_csv(RAW / f, index_col=0, parse_dates=True)[c].astype(float)
new, old = fred("dxy.csv", "DTWEXBGS"), fred("dxy_old.csv", "DTWEXB")
both = pd.concat([new, old], axis=1, sort=True).dropna()
usd = new.combine_first(old * (both["DTWEXBGS"] / both["DTWEXB"]).iloc[0])   # spliced at first common day
eer = pd.read_csv(RAW / "eer.csv").pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE")
eer.index = pd.to_datetime(eer.index)
vix = fred("fred_safe_haven.csv", "VIXCLS")
# robustness: bilateral rates against the USD (FRED quotes CHF and JPY per USD -> inverted, + = appreciation)
daily = pd.DataFrame({"USD": usd, "CHF": eer["CH"], "JPY": eer["JP"], "VIX": vix,
                      "CHF_USD": 1 / fred("fred_safe_haven.csv", "DEXSZUS"),
                      "JPY_USD": 1 / fred("fred_safe_haven.csv", "DEXJPUS")}).sort_index()
CURRENCIES = ["USD", "CHF", "JPY", "CHF_USD", "JPY_USD"]   # main: first three; robustness: bilateral
LABEL = {"USD": "USD\n(broad index)", "CHF": "CHF\n(NEER)", "JPY": "JPY\n(NEER)",
         "CHF_USD": "CHF vs USD\n(robustness)", "JPY_USD": "JPY vs USD\n(robustness)"}
w = daily.resample("W-FRI").last().loc["2000-01-01":]
d = pd.DataFrame({c: 100 * np.log(w[c]).diff() for c in CURRENCIES})
d["dVIX"] = w["VIX"].diff()
d["D25"] = (d.index >= BREAK).astype(float)
d["dVIX_x_D25"] = d["dVIX"] * d["D25"]

rows, est, text = {}, [], []
for cur in CURRENCIES:
    s = d[[cur, "dVIX", "dVIX_x_D25"]].dropna()
    res = sm.OLS(s[cur], sm.add_constant(s[["dVIX", "dVIX_x_D25"]])).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
    tt = res.t_test("dVIX + dVIX_x_D25 = 0")
    since = (float(tt.effect[0]), float(tt.sd[0][0]), float(tt.pvalue))
    rows[cur] = {"Safe-haven effect b (% per VIX point)": res.params["dVIX"], "p-value, b": res.pvalues["dVIX"],
                 "Change since 2025, c": res.params["dVIX_x_D25"], "p-value, c": res.pvalues["dVIX_x_D25"],
                 "Effect since 2025, b + c": since[0], "p-value, b + c": since[2],
                 "R²": res.rsquared, "Observations (weeks)": int(res.nobs)}
    for stat, b, se, p in [("b", res.params["dVIX"], res.bse["dVIX"], res.pvalues["dVIX"]),
                           ("c", res.params["dVIX_x_D25"], res.bse["dVIX_x_D25"], res.pvalues["dVIX_x_D25"]),
                           ("b+c", *since)]:
        est.append(dict(currency=cur, stat=stat, estimate=b, se=se, pvalue=p))
    est += [dict(currency=cur, stat="r2", estimate=res.rsquared, se=None, pvalue=None),
            dict(currency=cur, stat="observations", estimate=int(res.nobs), se=None, pvalue=None)]
    text.append(f"=== {cur}\n{res.summary().as_text()}\n\nb + c (since 2025): {since[0]:.4f} (SE {since[1]:.4f}, p = {since[2]:.3f})\n")
    print(f"{cur}: b = {res.params['dVIX']:+.3f} (p {res.pvalues['dVIX']:.3f}), c = {res.params['dVIX_x_D25']:+.3f} "
          f"(p {res.pvalues['dVIX_x_D25']:.3f}), b+c = {since[0]:+.3f} (p {since[2]:.3f}), N = {int(res.nobs)}")
RES.mkdir(exist_ok=True)
pd.DataFrame(est).to_csv(RES / "r6_estimates.csv", index=False)
(RES / "r6_safe_haven_regression.txt").write_text(
    f"R6: dlog FX_j,t = a_j + b_j dVIX_t + c_j (dVIX_t x D_t^2025+) + u_j,t; weekly {d.index[1].date()}-"
    f"{d.index[-1].date()}; Newey-West SE ({NW_LAGS} lags)\n\n" + "\n".join(text))
table = pd.DataFrame(rows).rename(columns=LABEL)
p_rows = [r for r in table.index if r.startswith("p-value")]
ld.save_table(
    table, "r6_safe_haven_table",
    title="Table R6: Safe-haven behaviour of the dollar, franc and yen (weekly, % change per VIX point)",
    note=(f"Own calculations. Weekly (Friday), {d.index[1].date()}–{d.index[-1].date()}. Regression of the weekly change "
          "in the log exchange rate (%, + = appreciation) on the change in the VIX and its interaction with a dummy for "
          f"2025 onwards. USD: Fed nominal broad dollar index; CHF, JPY: BIS nominal effective exchange rates (broad); "
          "robustness: CHF and JPY against the USD (bilateral, FRED). "
          f"p-values from Newey-West standard errors ({NW_LAGS} lags). Sources: Federal Reserve Board and CBOE via FRED; BIS."),
    indented=p_rows,
    decimals={**{r: 3 for r in table.index}, "R²": 2, "Observations (weeks)": 0})

# rolling one-year (52-week) b_j for USD and CHF
WIN = 52
roll = pd.DataFrame({c: d[c].rolling(WIN).cov(d["dVIX"]) / d["dVIX"].rolling(WIN).var() for c in ["USD", "CHF"]}).dropna()
fig, ax = plt.subplots(figsize=(8, 3.4))
for c in ["USD", "CHF"]:
    ax.plot(roll.index, roll[c], color=COLORS[c], lw=1.4, label={"USD": "US dollar (broad index)", "CHF": "Swiss franc (BIS NEER)"}[c])
ax.axhline(0, color="#52514e", lw=0.8)
ax.axvline(pd.Timestamp(BREAK), color="#9a9994", lw=0.8, ls="--")
ax.set_ylabel("% per VIX point")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(axis="y", color="#e4e3df", lw=0.8)
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(FIG / "r6_rolling_beta_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG / "r6_rolling_beta_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.text(0.01, -0.02, "Rolling 52-week coefficient of the weekly change in the log exchange rate (%, + = appreciation) on the "
         "weekly change in the VIX.\nDashed: 2025. Sources: Federal Reserve Board and CBOE via FRED; BIS.",
         fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG / "r6_rolling_beta.png", dpi=300, bbox_inches="tight")
print("saved", FIG / "r6_rolling_beta.png")

# =============================================================================================
# R6b: pass-through of the franc's exchange rate to Swiss import prices (quarterly)
# =============================================================================================
# dlog P_t = a + sum_{k=0..K} beta_k dlog NEER_{t-k} (+ gamma dlog Brent_t) + u_t
# P: Swiss import price index (BFS via Eurostat STS, 2021 = 100; industry total B-D; robustness:
# manufactured goods C); NEER: BIS nominal effective exchange rate of the franc (+ = appreciation);
# Brent in USD (robustness: oil is a large, dollar-priced share of the total index).
# Checked against the BFS detailed results (inputs/su-q-05.04.04.02-ipi-det.xlsx, 21 Nov 2026): Eurostat C =
# BFS C rebased; B-D tracks the BFS total; R6b on the BFS file gives the same sum of betas.
# Quarterly averages of monthly / daily data, only complete quarters; dlog in %.
# Cumulative pass-through after one year = sum of beta_0..beta_4 (elasticity; < 0 = appreciation
# lowers import prices); a 10% appreciation changes import prices by 10 x this sum (in %).
K, NW_Q = 4, 4
ip = pd.read_csv(RAW / "import_prices_ch.csv").pivot_table(index="TIME_PERIOD", columns="cpa2_1", values="OBS_VALUE")
ip.index = pd.to_datetime(ip.index)
monthly = pd.DataFrame({"P_total": ip["CPA_B-D"], "P_manuf": ip["CPA_C"],
                        "oil": fred("oil.csv", "POILBREUSDM")})
mq = monthly.resample("QE").mean()[monthly.resample("QE").count().min(axis=1) == 3]   # complete quarters only
neer_q = eer["CH"].dropna().resample("QE").mean()
q = mq.join(neer_q.rename("NEER"), how="left")
dq = 100 * np.log(q).diff()
for k in range(K + 1):
    dq[f"dNEER_L{k}"] = 100 * np.log(neer_q).diff().shift(k).reindex(dq.index)
LAGS = [f"dNEER_L{k}" for k in range(K + 1)]

SPECS = {"(1) Industry total": ("P_total", []),
         "(2) + oil price": ("P_total", ["oil"]),
         "(3) Manufactured goods": ("P_manuf", [])}
rows_b, est_b, text_b, horizon = {}, [], [], {}
for name, (dep, ctrl) in SPECS.items():
    s = dq[[dep] + LAGS + ctrl].dropna()
    res = sm.OLS(s[dep], sm.add_constant(s[LAGS + ctrl])).fit(cov_type="HAC", cov_kwds={"maxlags": NW_Q})
    cum = [res.t_test(" + ".join(LAGS[:h + 1]) + " = 0") for h in range(K + 1)]
    horizon[name] = pd.DataFrame({"estimate": [float(t.effect[0]) for t in cum],
                                  "se": [float(t.sd[0][0]) for t in cum]}, index=range(K + 1))
    lr = cum[-1]
    row = {}
    for k, v in enumerate(LAGS):
        row[f"β{k} (quarter t−{k})" if k else "β0 (quarter t)"] = res.params[v]
        row[f"SE β{k}"] = res.bse[v]
    if ctrl:
        row["Brent oil price (USD)"], row["SE oil"] = res.params["oil"], res.bse["oil"]
    row["Pass-through after one year, Σβ"] = float(lr.effect[0])
    row["SE Σβ"] = float(lr.sd[0][0])
    row["Effect of a 10% appreciation (%)"] = 10 * float(lr.effect[0])
    row["R²"], row["Observations (quarters)"] = res.rsquared, int(res.nobs)
    rows_b[name] = row
    pvals = {**{v: res.pvalues[v] for v in LAGS + ctrl}, "sum": float(lr.pvalue)}
    for v in LAGS + ctrl:
        est_b.append(dict(spec=name, stat=v, estimate=res.params[v], se=res.bse[v], pvalue=res.pvalues[v]))
    est_b += [dict(spec=name, stat="sum_beta", estimate=float(lr.effect[0]), se=float(lr.sd[0][0]), pvalue=pvals["sum"]),
              dict(spec=name, stat="r2", estimate=res.rsquared, se=None, pvalue=None),
              dict(spec=name, stat="observations", estimate=int(res.nobs), se=None, pvalue=None),
              dict(spec=name, stat="sample", estimate=f"{s.index[0].to_period('Q')}-{s.index[-1].to_period('Q')}",
                   se=None, pvalue=None)]
    text_b.append(f"=== {name}: dependent variable dlog {dep}\n{res.summary().as_text()}\n\n"
                  f"Sum beta_0..beta_{K}: {float(lr.effect[0]):.4f} (SE {float(lr.sd[0][0]):.4f}, p = {float(lr.pvalue):.3f})\n")
    print(f"R6b {name}: sum beta = {float(lr.effect[0]):+.3f} (SE {float(lr.sd[0][0]):.3f}, p {float(lr.pvalue):.3f}); "
          f"10% appreciation -> {10 * float(lr.effect[0]):+.1f}% import prices; N = {int(res.nobs)}, "
          f"{s.index[0].to_period('Q')}-{s.index[-1].to_period('Q')}")

pd.DataFrame(est_b).to_csv(RES / "r6b_estimates.csv", index=False)
pd.concat(horizon, names=["spec", "quarter"]).to_csv(RES / "r6b_cumulative_pass_through.csv")
(RES / "r6b_pass_through_regression.txt").write_text(
    f"R6b: dlog P_t = a + sum_k=0..{K} beta_k dlog NEER_CHF,t-k (+ gamma dlog Brent_t) + u_t; quarterly; "
    f"Newey-West SE ({NW_Q} lags)\n\n" + "\n".join(text_b))
table_b = pd.DataFrame(rows_b)
order = [r for r in table_b.index if r.startswith(("β", "SE β"))] + ["Brent oil price (USD)", "SE oil"]
table_b = table_b.reindex(order + [r for r in table_b.index if r not in order])
sample = f"{dq[LAGS + ['P_total']].dropna().index[0].to_period('Q')}–{dq[LAGS + ['P_total']].dropna().index[-1].to_period('Q')}"
ld.save_table(
    table_b, "r6b_pass_through_table",
    title="Table R6b: Pass-through of the franc's exchange rate to Swiss import prices (quarterly)",
    note=(f"Own calculations. Quarterly, {sample}. Regression of the quarterly change in the log import price index (%) on the "
          f"current and {K} lagged quarterly changes in the log nominal effective exchange rate of the franc (%, + = "
          "appreciation). Σβ = cumulative pass-through after one year (elasticity). (2) adds the change in the log Brent "
          "oil price in USD. Quarterly averages of monthly and daily data. Standard errors (SE) are Newey-West "
          f"({NW_Q} lags). Sources: Swiss Federal Statistical Office (import price index, via Eurostat); BIS; IMF via FRED."),
    indented=[r for r in table_b.index if r.startswith("SE")],
    decimals={**{r: 3 for r in table_b.index}, "Effect of a 10% appreciation (%)": 1, "R²": 2,
              "Observations (quarters)": 0})

# cumulative pass-through by horizon, (1) with 95% band
h1 = horizon["(1) Industry total"]
fig, ax = plt.subplots(figsize=(6, 3.2))
ax.fill_between(h1.index, h1["estimate"] - 1.96 * h1["se"], h1["estimate"] + 1.96 * h1["se"], color=COLORS["CHF"], alpha=0.18, lw=0)
ax.plot(h1.index, h1["estimate"], color=COLORS["CHF"], marker="o", lw=1.6, label="Industry total")
h3 = horizon["(3) Manufactured goods"]
ax.plot(h3.index, h3["estimate"], color="#52514e", marker="s", ms=4, lw=1.1, ls="--", label="Manufactured goods")
ax.axhline(0, color="#52514e", lw=0.8)
ax.set_xticks(range(K + 1), ["t"] + [f"t+{k}" for k in range(1, K + 1)])
ax.set_xlabel("Quarters after the exchange-rate change")
ax.set_ylabel("Cumulative elasticity")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(axis="y", color="#e4e3df", lw=0.8)
ax.legend(frameon=False, fontsize=8, loc="upper right")
fig.tight_layout()
fig.savefig(FIG / "r6b_pass_through_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG / "r6b_pass_through_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.text(0.01, -0.02, f"Cumulative response of Swiss import prices to a 1% appreciation of the franc (NEER), {sample}; "
         "shaded: 95% band (Newey-West).\nSources: Swiss Federal Statistical Office via Eurostat; BIS.",
         fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG / "r6b_pass_through.png", dpi=300, bbox_inches="tight")
plt.close("all")
print("saved", FIG / "r6b_pass_through.png")
