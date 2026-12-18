"""R7 - Event study: did the dollar recover after the US tariff announcement of April 2025,
and was the episode a financial crisis?

Question 1 (recovery). Figure 3 shows the broad dollar index over 30 trading days only. If the
fall in April 2025 was a temporary flight out of US assets, the dollar should have recovered
over longer windows, as it gave back its crisis gains after Lehman and Covid-19. We compute
cumulative abnormal returns (CAR) over windows of up to 250 trading days, with the same windows
for the three episodes of Figure 3.

Day 0 = last close before the event (12 Sep 2008, 21 Feb 2020, 2 Apr 2025: the tariffs were
announced after the US close on 2 April). Daily return r_t = 100 * dlog(broad dollar index), in %.
Abnormal return AR_t = r_t - E[r_t]; CAR(a, b) = sum of AR_t over days a..b.

Normal-return models, estimated over days -530..-31 (500 trading days that end 30 days before
day 0, so that the estimation window excludes anticipation):
  (1) zero mean (random walk, main): E[r_t] = 0. Exchange rates are close to a random walk
      (Meese and Rogoff 1983), and a non-zero mean adds a drift of mean * days that dominates long
      windows (in 2025 it would lower the 250-day CAR from -4.8% to -7.5%; see model (3)).
  (2) factor model: E[r_t] = b1 * dVIX_t + b2 * dDGS2_t (no constant, for the same reason): the
      dollar's usual response to global risk (VIX, index points) and to US monetary policy
      expectations (2-year Treasury yield, in bp). AR = the part of the move not explained by
      risk and rates.
  (3) constant mean (robustness, printed and in the estimates file only).
Inference (MacKinlay 1997, eq. 11; Campbell, Lo and MacKinlay 1997, eqs. 4.4.9 and 4.4.12):
Var(CAR) = sigma^2 * (L + i' X_W (X'X)^-1 X_W' i) with sigma^2 from the estimation window,
L = length of the window (zero mean: sigma^2 * L). Because a single event
gives no cross-section and volatility rises in stress, we also report an empirical p-value for
the 2025 zero-mean CARs: the share of all L-day windows 2006-2024 with an absolute cumulative
change at least as large.
"Recovery" test: CAR(11, b) for b = 60, 90, 250, i.e. the change after the first ten days.
A recovery means CAR(11, b) > 0 for the 2025 episode.

Question 2 (crisis). Market-stress indicators per episode: VIX on day 0, VIX peak and days
with the VIX above 30 within 250 trading days; St. Louis Fed Financial Stress Index (STLFSI4,
weekly, 0 = average stress since 1993): peak and weeks above 0 within 52 weeks.

Data (data/raw/, 01_download.py): fred_safe_haven.csv (DTWEXBGS, VIXCLS, DGS2), fred_stress.csv
(STLFSI4).
Full-reversal test: H0: CAR(11, b) = -CAR(1, 10), i.e. by day b the dollar regained what it lost in
the first ten days (results/r7_reversal_test.csv).

Output: results/r7_event_study_estimates.csv (all models and windows), results/r7_stress.csv,
        results/r7_reversal_test.csv,
        results/r7_event_study_table.{html,csv} (Word), results/r7_factor_model.txt,
        figures/r7_event_study_paper.{png,pdf} (Figure B14), figures/r7_event_study.png (notes)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
from scipy import stats
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
RAW, RES, FIG = ROOT / "data" / "raw", ROOT / "results", ROOT / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})

EVENTS = {"Lehman 2008": "2008-09-12", "Covid-19 2020": "2020-02-21", "US tariffs 2025": "2025-04-02"}
EP_COLORS = {"Lehman 2008": "#c4c3bf", "Covid-19 2020": "#8a8985", "US tariffs 2025": "#1f1e1c"}  # as in 08
FACTOR_COLOR = "#2a78d6"
EST = (-530, -31)                       # estimation window (trading days relative to day 0)
WINDOWS = [(-29, 0), (1, 1), (1, 5), (1, 10), (1, 30), (1, 60), (1, 90), (1, 120), (1, 250),
           (11, 60), (11, 90), (11, 250)]
PLOT = (-60, 250)                       # days shown in the figure
REF_END = "2024-12-31"                  # empirical p-values: windows that end before 2025

# --- data ---------------------------------------------------------------------------------
d = pd.read_csv(RAW / "fred_safe_haven.csv", index_col=0, parse_dates=True)
days = d["DTWEXBGS"].dropna().index                     # trading days of the dollar index (2006-)
d = d.sort_index().ffill().loc[days]                    # VIX, yields on US holidays: last value
r = pd.DataFrame({"r": 100 * np.log(d["DTWEXBGS"]).diff(),     # % (+ = dollar appreciates)
                  "dVIX": d["VIXCLS"].diff(),                  # index points
                  "dDGS2": 100 * d["DGS2"].diff()}).dropna()   # bp
stress = pd.read_csv(RAW / "fred_stress.csv", index_col=0, parse_dates=True)["STLFSI4"].dropna()

# Empirical distribution of L-day cumulative changes, 2006-2024 (all overlapping windows)
ref = r.loc[:REF_END, "r"]
def empirical_p(car: float, length: int) -> float:
    sums = ref.rolling(length).sum().dropna()
    return float((sums.abs() >= abs(car)).mean())


# --- event study --------------------------------------------------------------------------
rows, paths, fits, txt = [], {}, {}, []
for name, day0 in EVENTS.items():
    i0 = r.index.searchsorted(pd.Timestamp(day0), side="right") - 1   # position of day 0
    assert r.index[i0] == pd.Timestamp(day0), f"{day0} is not a trading day"
    rel = np.arange(len(r)) - i0                                       # event time
    e = r.assign(t=rel).set_index("t")
    est = e.loc[EST[0]:EST[1]]
    ev = e.loc[PLOT[0]:PLOT[1]]
    models = {}
    # (1) zero mean
    s2 = float((est["r"] ** 2).mean())
    models["zero mean"] = (ev["r"], lambda W: s2 * len(W))
    # (2) factor model without constant
    X = est[["dVIX", "dDGS2"]]
    fit = sm.OLS(est["r"], X).fit()
    fits[name] = fit
    txt.append(f"=== {name} (estimation days {EST[0]}..{EST[1]}: "
               f"{est.index.size} days, {r.index[i0 + EST[0]].date()} to {r.index[i0 + EST[1]].date()})\n"
               + fit.summary().as_text())
    XtX_inv = np.linalg.inv(X.T.values @ X.values)
    s2f = float(fit.mse_resid)
    pred = ev[["dVIX", "dDGS2"]] @ fit.params
    def var_factor(W, XtX_inv=XtX_inv, s2f=s2f, ev=ev):
        xw = ev.loc[W, ["dVIX", "dDGS2"]].values.sum(axis=0)          # i' X_W
        return s2f * (len(W) + xw @ XtX_inv @ xw)
    models["factor model"] = (ev["r"] - pred, var_factor)
    # (3) constant mean (robustness)
    mu, s2m, T = float(est["r"].mean()), float(est["r"].var()), len(est)
    models["constant mean"] = (ev["r"] - mu, lambda W, s2m=s2m, T=T: s2m * (len(W) + len(W) ** 2 / T))

    paths[name] = {m: ar.loc[1:].cumsum() for m, (ar, _) in models.items()}
    paths[name]["level"] = ev["r"].cumsum() - ev["r"].loc[:0].sum()   # log change vs day 0 (incl. pre-event)
    paths[name]["normal"] = pred.loc[1:].cumsum()
    paths[name]["se_zero"] = np.sqrt(s2 * np.arange(1, len(ev.loc[1:]) + 1))
    paths[name]["se_factor"] = pd.Series([np.sqrt(var_factor(list(range(1, k + 1))))
                                          for k in range(1, len(ev.loc[1:]) + 1)], index=ev.loc[1:].index)
    for model, (ar, var) in models.items():
        for a, b in WINDOWS:
            W = list(range(a, b + 1))
            if b > ev.index.max():
                continue
            car, se = float(ar.loc[a:b].sum()), float(np.sqrt(var(W)))
            p = float(2 * stats.norm.sf(abs(car / se)))
            emp = empirical_p(car, len(W)) if model == "zero mean" else np.nan
            rows.append(dict(episode=name, model=model, window=f"{a}..{b}", start=a, end=b,
                             car=car, se=se, pvalue=p, empirical_p=emp))
    print(f"{name}: factor model b_VIX = {fit.params['dVIX']:+.4f} (t {fit.tvalues['dVIX']:.1f}), "
          f"b_DGS2 = {fit.params['dDGS2']:+.4f} (t {fit.tvalues['dDGS2']:.1f}), R2 = {fit.rsquared:.2f}; "
          f"sigma (zero mean) = {np.sqrt(s2):.3f}% per day")

est_df = pd.DataFrame(rows)
RES.mkdir(exist_ok=True)
est_df.to_csv(RES / "r7_event_study_estimates.csv", index=False)
(RES / "r7_factor_model.txt").write_text("\n\n".join(txt), encoding="utf-8")

show = est_df.pivot_table(index=["start", "end"], columns=["episode", "model"], values="car").round(2)
print("\nCAR (%), all models:\n", show.to_string())
e25 = est_df[(est_df.episode == "US tariffs 2025") & (est_df.model == "zero mean")]
print("\n2025, zero mean: CAR, SE, p, empirical p\n",
      e25[["window", "car", "se", "pvalue", "empirical_p"]].round(3).to_string(index=False))

# Full-reversal test (2025): H0: CAR(11, b) = -CAR(1, 10), i.e. the dollar regained its loss of the
# first ten days by day b. Treats CAR(1, 10) as given (conditional test), SE of CAR(11, b).
rev = []
for model in ("zero mean", "factor model"):
    g = est_df[(est_df.episode == "US tariffs 2025") & (est_df.model == model)].set_index("window")
    first = g.loc["1..10", "car"]
    for b in (60, 90, 250):
        car, se = g.loc[f"11..{b}", "car"], g.loc[f"11..{b}", "se"]
        z = (car + first) / se
        rev.append(dict(model=model, window=f"11..{b}", car=car, full_reversal=-first, se=se, z=z,
                        pvalue=float(2 * stats.norm.sf(abs(z)))))
rev = pd.DataFrame(rev)
rev.to_csv(RES / "r7_reversal_test.csv", index=False)
print("\nFull-reversal test, 2025 (H0: CAR(11,b) = -CAR(1,10)):\n", rev.round(3).to_string(index=False))

# --- stress indicators --------------------------------------------------------------------
srows = {}
for name, day0 in EVENTS.items():
    i0 = d.index.get_loc(pd.Timestamp(day0))
    vix = d["VIXCLS"].iloc[i0 + 1:i0 + 251]
    st_pre = stress.loc[:day0].iloc[-1]
    st = stress.loc[pd.Timestamp(day0) + pd.Timedelta(days=1):].iloc[:52]
    srows[name] = {"VIX on day 0": d["VIXCLS"].iloc[i0], "VIX peak (days 1-250)": vix.max(),
                   "Days with VIX > 30 (days 1-250)": int((vix > 30).sum()),
                   "Financial stress index before day 0": st_pre,
                   "Financial stress index, peak (52 weeks)": st.max(),
                   "Weeks with financial stress index > 0 (52 weeks)": int((st > 0).sum())}
stress_df = pd.DataFrame(srows)
stress_df.to_csv(RES / "r7_stress.csv")
print("\nStress indicators:\n", stress_df.round(2).to_string())

# --- Word table ------------------------------------------------------------------------------
lab = lambda a, b: f"Days {a} to {b}" if a != b else f"Day {a}"
tab = pd.DataFrame({
    f"{ep}\n({'factor model' if m == 'factor model' else 'zero mean'})" if ep == "US tariffs 2025" else ep:
        est_df[(est_df.episode == ep) & (est_df.model == m)].set_index(["start", "end"])["car"]
    for ep, m in [("Lehman 2008", "zero mean"), ("Covid-19 2020", "zero mean"),
                  ("US tariffs 2025", "zero mean"), ("US tariffs 2025", "factor model")]})
tab.index = [lab(a, b) for a, b in tab.index]
ld.save_table(tab, "r7_event_study_table",
              "Table B13: Cumulative abnormal returns of the broad US dollar index (%)",
              "Own calculations. Day 0: last close before the event. Zero mean: cumulative log change; "
              "factor model: net of the dollar's usual response to the VIX and the 2-year Treasury yield, "
              f"estimated over days {EST[0]} to {EST[1]}. Sources: Federal Reserve Board and CBOE via FRED.")

# --- Figure B14 ------------------------------------------------------------------------------
def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e4e3df", lw=0.8)


def marks(ax, top):
    for h in (30, 60, 90, 120, 250):
        ax.axvline(h, color="#d6d5d0", lw=0.8, ls=":", zorder=0)
        ax.text(h, top, str(h), fontsize=7, color="#7a7974", ha="center", va="bottom")


fig, (ax_a, ax_b, ax_c) = plt.subplots(1, 3, figsize=(13.5, 4.0), gridspec_kw={"wspace": 0.28})
# (a) broad dollar index, all three episodes (log change from day 0, incl. the pre-event window)
for name, p in paths.items():
    ax_a.plot(p["level"].index, p["level"], color=EP_COLORS[name], lw=2.4 if "2025" in name else 1.6,
              label=name)
ax_a.axhline(0, color="#52514e", lw=0.8)
ax_a.axvline(0, color="#52514e", lw=0.8)
ax_a.set_ylim(-9, 17)
ax_a.set_xlim(PLOT[0], PLOT[1] + 5)
marks(ax_a, 17)
ax_a.set_title("(a) Broad dollar index, % change from day 0", loc="left", fontsize=9.5,
               fontweight="bold", pad=14)
ax_a.legend(frameon=False, fontsize=7.5, loc="upper left")
# (b) 2025: zero-mean CAR with its 95% band, factor-model CAR and the factor model's normal return
p25 = paths["US tariffs 2025"]
band = 1.96 * pd.Series(p25["se_zero"], index=p25["zero mean"].index)
ax_b.fill_between(band.index, -band, band, color="#1f1e1c", alpha=0.08, lw=0,
                  label="95% band, random walk")
ax_b.plot(p25["zero mean"].index, p25["zero mean"], color="#1f1e1c", lw=2.2, label="CAR, zero mean")
ax_b.plot(p25["factor model"].index, p25["factor model"], color=FACTOR_COLOR, lw=1.6,
          label="CAR, factor model")
ax_b.plot(p25["normal"].index, p25["normal"], color=FACTOR_COLOR, lw=1.1, ls="--",
          label="Normal return (VIX, 2-year yield)")
ax_b.axhline(0, color="#52514e", lw=0.8)
ax_b.set_ylim(-10, 10)
ax_b.set_xlim(0, PLOT[1] + 5)
marks(ax_b, 10)
ax_b.set_title("(b) Tariffs 2025: cumulative abnormal return, %", loc="left", fontsize=9.5,
               fontweight="bold", pad=14)
ax_b.legend(frameon=False, fontsize=7.5, loc="upper left")
for ax in (ax_a, ax_b):
    ax.set_xlabel("Trading days after day 0", fontsize=8.5)
# (c) financial stress index, weeks around each episode
for name, day0 in EVENTS.items():
    t0 = pd.Timestamp(day0)
    s = stress.loc[t0 - pd.Timedelta(weeks=8):t0 + pd.Timedelta(weeks=53)]
    wk = ((s.index - t0).days / 7).round().astype(int)
    ax_c.plot(wk, s.values, color=EP_COLORS[name], lw=2.4 if "2025" in name else 1.6, label=name)
ax_c.axhline(0, color="#52514e", lw=0.8)
ax_c.axvline(0, color="#52514e", lw=0.8)
ax_c.set_xlim(-8, 53)
ax_c.set_xlabel("Weeks after day 0", fontsize=8.5)
ax_c.set_title("(c) Financial stress index", loc="left", fontsize=9.5,
               fontweight="bold", pad=14)
ax_c.legend(frameon=False, fontsize=7.5, loc="upper right")
for ax in (ax_a, ax_b, ax_c):
    style(ax)
fig.savefig(FIG / "r7_event_study_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG / "r7_event_study_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.text(0.01, -0.04,
         "Sources: Federal Reserve Board, CBOE and Federal Reserve Bank of St. Louis via FRED. Day 0: last "
         "close before the event (12 Sep 2008, 21 Feb 2020, 2 Apr 2025). (a) log change of the nominal broad dollar "
         "index.\n(b) band: +/-1.96 x daily SD x sqrt(days) (random walk); factor model: daily dollar returns on the change "
         f"in the VIX and the 2-year Treasury yield, estimated over days {EST[0]} to {EST[1]}. (c) St. Louis Fed "
         "Financial Stress Index (STLFSI4), weekly.", fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG / "r7_event_study.png", dpi=300, bbox_inches="tight")
plt.close(fig)
print("saved", FIG / "r7_event_study_paper.pdf")
