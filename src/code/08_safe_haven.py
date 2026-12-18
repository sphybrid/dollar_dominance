"""Figure 3 (Section 5.2) and Figure B5: does the dollar still act as a safe haven?

Figure 3, three stress episodes: the Lehman bankruptcy (day 0 = last close 12 Sep 2008),
the Covid-19 sell-off (21 Feb 2020) and the US tariff announcement (2 Apr 2025).
  (a) broad US dollar index, (c) CHF and (d) JPY against the USD: % change over the
      first 30 trading days;
  (b) change in 10-year government bond yields after 10 trading days: US Treasuries,
      Japanese government bonds (JGB) and Swiss Confederation bonds.
Figure B5: rolling two-year (104-week) beta of weekly changes in the broad dollar index
  on weekly changes in the VIX (USD only:
  the CHF is distorted by the SNB minimum exchange rate 2011-15).
Exchange rates: + = currency appreciates (USD: against the broad basket; CHF, JPY: against USD).

Data (downloaded by 01_download.py into data/raw/):
  fred_safe_haven.csv   FRED: DTWEXBGS, DEXSZUS, DEXJPUS, VIXCLS, DGS10, DGS2
  snb_yields.csv        SNB cube rendoblid (10J0 = Confederation 10y, 10J1 = German Bund 10y)
  jgb_yields.csv        Japanese Ministry of Finance, JGB constant-maturity yields
Output: figures/safe_haven.png (with notes), safe_haven_paper.png, safe_haven_beta.png,
        safe_haven_slides.pdf (presentation), safe_haven_chf_v2.pdf (presentation V2: dollar
        paths plus the franc against the USD in 2025), data/processed/safe_haven_episodes.csv
        (yield changes after 10 days, incl. the 2-year Treasury, DGS2, cited in the text)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.axes import Axes

ROOT = Path(__file__).parents[2]
FIG_DIR, RAW = ROOT / "figures", ROOT / "data" / "raw"


# --- data ------------------------------------------------------------------------------
d = pd.read_csv(RAW / "fred_safe_haven.csv", index_col=0, parse_dates=True)
trading_days = d["DTWEXBGS"].dropna().index      # trading days of the dollar index (from 2006)

# SNB and JGB yields (10-year government bonds), merged with the FRED data
snb = pd.read_csv(RAW / "snb_yields.csv", index_col=0, parse_dates=["Date"]).dropna(subset=["Value"])
d["CH10"] = snb[snb.D0 == "10J0"].set_index("Date")["Value"]
d["DE10"] = snb[snb.D0 == "10J1"].set_index("Date")["Value"]

jgb = pd.read_csv(RAW / "jgb_yields.csv", index_col=0)
jgb["Date"] = pd.to_datetime(jgb["Date"], errors="coerce")
d["JP10"] = pd.to_numeric(jgb.dropna(subset=["Date"]).set_index("Date")["10Y"], errors="coerce")  # "-" = no data

# fill holidays (e.g. Swiss/Japanese) with the last value, then keep dollar-index trading days only
d = d.sort_index().ffill().loc[trading_days]


# --- event windows ---------------------------------------------------------------------
EPISODES = {"Lehman 2008": "2008-09-12", "Covid-19 2020": "2020-02-21", "US tariffs 2025": "2025-04-02"}
EP_COLORS = {"Lehman 2008": "#c4c3bf", "Covid-19 2020": "#8a8985", "US tariffs 2025": "#1f1e1c"}
CUR_COLORS = {"USD": "C0", "JPY": "C3", "CHF": "C4"}        # as in 03_timeseries.py
H, K = 30, 10                                               # path length, horizon for yields
paths, yields = {}, {}
for name, start in EPISODES.items():
    x = d.loc[start:].iloc[:H + 1]
    s = x.iloc[0]
    # Why logarithmic returns? Because they are additive over time and symmetric for appreciation and depreciation. For example, a 10% appreciation followed by a 10% depreciation results in a net change of -1%, which is captured by log returns as log(1.1) + log(0.9) = -0.00995.
    paths[name] = pd.DataFrame({"USD": 100 * np.log(x.DTWEXBGS / s.DTWEXBGS),
                                "CHF": -100 * np.log(x.DEXSZUS / s.DEXSZUS),
                                "JPY": -100 * np.log(x.DEXJPUS / s.DEXJPUS)}).reset_index(drop=True)
    yields[name] = {c: 100 * (x[c].iloc[K] - s[c]) for c in ["DGS10", "DGS2", "JP10", "CH10", "DE10"]}
    print(f"{name}: VIX {s.VIXCLS:.0f} -> max {x.VIXCLS.max():.0f} | FX day {H}: "
          + " ".join(f"{c} {paths[name][c].iloc[-1]:+.1f}" for c in ["USD", "CHF", "JPY"])
          + f" | yields day {K} (bp): " + " ".join(f"{c} {v:+.0f}" for c, v in yields[name].items()))
pd.DataFrame(yields).T.to_csv(ROOT / "data" / "processed" / "safe_haven_episodes.csv")
# Paper and presentation (slide 1) quote the franc after K days and the dollar after H days
for name, p in paths.items():
    print(f"{name}: day {K}: USD {p['USD'].iloc[K]:+.1f}, CHF vs USD {p['CHF'].iloc[K]:+.1f} "
          f"(max within {K} days {p['CHF'].iloc[:K + 1].max():+.1f}) | day {H}: USD {p['USD'].iloc[H]:+.1f}")
# TODO: add comments about co-movement of DGS10 and DE10 yields (Bunds) in 2008 where Japan and Switzerland were the only safe havens.
# --- Figure 3 ----------------------------------------------------------------------------
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def draw_paths(ax: Axes, col: str, title: str) -> None:
    """One line panel: path of currency `col` in the three episodes (also used for the slides)."""
    ends = {n: p[col].iloc[-1] for n, p in paths.items()}
    span = np.ptp([p[col].values for p in paths.values()]) or 1
    ypos, last = {}, -np.inf                                 # spread end labels vertically
    for n in sorted(ends, key=ends.get):
        ypos[n] = max(ends[n], last + 0.17 * span)
        last = ypos[n]
    for n, p in paths.items():
        ax.plot(p.index, p[col], color=EP_COLORS[n], lw=2.6 if "2025" in n else 1.8)
        ax.text(H + 0.8, ypos[n], f"{n}\n{ends[n]:+.1f}%", va="center", fontsize=8, color="#1f1e1c")
    ax.axhline(0, color="#52514e", lw=0.8)
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
    ax.set_xlim(0, H + 9)
    ax.set_xticks(range(0, H + 1, 5))
    ax.spines["bottom"].set_bounds(0, H)
    ax.grid(axis="y", color="#e4e3df", lw=0.8)
    style(ax)


fig, axes = plt.subplots(2, 2, figsize=(11, 7.4), gridspec_kw={"wspace": 0.42, "hspace": 0.36})
(ax_a, ax_b), (ax_c, ax_d) = axes
for ax, col, title in [(ax_a, "USD", "(a) Broad US dollar index (% change)"),
                       (ax_c, "CHF", "(c) Swiss franc against USD (% change)"),
                       (ax_d, "JPY", "(d) Japanese yen against USD (% change)")]:
    draw_paths(ax, col, title)
for ax in (ax_c, ax_d):
    ax.set_xlabel("Trading days after start of episode", fontsize=8.5)

BONDS = [("DGS10", "US Treasuries", "USD"), ("JP10", "Japanese govt. bonds", "JPY"),
         ("CH10", "Swiss Confederation", "CHF")]
bw = 0.25
for k, (code, label, cur) in enumerate(BONDS):
    for i, n in enumerate(EPISODES):
        v = yields[n][code]
        ax_b.bar(i + (k - 1) * (bw + 0.02), v, bw, color=CUR_COLORS[cur], label=label if i == 0 else None)
        ax_b.text(i + (k - 1) * (bw + 0.02), v + (2 if v >= 0 else -2), f"{v:+.0f}", ha="center",
                  va="bottom" if v >= 0 else "top", fontsize=8, color="#1f1e1c")
ax_b.axhline(0, color="#52514e", lw=0.8)
ax_b.set_xticks(range(len(EPISODES)), list(EPISODES), fontsize=8.5)
ax_b.set_ylim(-85, 30)
ax_b.set_title(f"(b) 10-year govt. bond yields after {K} days (bp)", loc="left", fontsize=10, fontweight="bold")
ax_b.legend(loc="lower right", frameon=False, fontsize=8)
ax_b.grid(axis="y", color="#e4e3df", lw=0.8)
style(ax_b)

fig.savefig(FIG_DIR / "safe_haven_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "safe_haven_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})   # for LaTeX

# Panel (a) on its own, for the presentation (presentation/presentation.tex in the paper repository)
fig_s, ax_s = plt.subplots(figsize=(6.2, 4.2))
draw_paths(ax_s, "USD", "Broad US dollar index (% change)")
ax_s.set_xlabel("Trading days after start of episode", fontsize=8.5)
fig_s.savefig(FIG_DIR / "safe_haven_slides.pdf", bbox_inches="tight", metadata={"CreationDate": None})
plt.close(fig_s)

# Presentation V2 (presentation/presentation_v2.tex): the same dollar paths plus the franc against
# the USD in the 2025 episode, in red
CHF_RED = "#c8102e"
fig_s, ax_s = plt.subplots(figsize=(6.2, 4.2))
for n, p in paths.items():
    ax_s.plot(p.index, p["USD"], color=EP_COLORS[n], lw=2.6 if "2025" in n else 1.8)
chf25 = paths["US tariffs 2025"]["CHF"]
ax_s.plot(chf25.index, chf25, color=CHF_RED, lw=2.4)
labels = [("Lehman 2008", paths["Lehman 2008"]["USD"].iloc[-1], "#1f1e1c"),
          ("Covid-19 2020", paths["Covid-19 2020"]["USD"].iloc[-1], "#1f1e1c"),
          ("CHF vs USD 2025", chf25.iloc[-1], CHF_RED),
          ("USD 2025", paths["US tariffs 2025"]["USD"].iloc[-1], "#1f1e1c")]
ypos, last = {}, np.inf                                   # spread end labels top-down
for lab, v, _ in sorted(labels, key=lambda t: -t[1]):
    ypos[lab] = min(v, last - 1.9)
    last = ypos[lab]
for lab, v, col in labels:
    ax_s.text(H + 0.8, ypos[lab], f"{lab}\n{v:+.1f}%".replace("-", "−"), va="center", fontsize=8, color=col,
              fontweight="bold" if col == CHF_RED else "normal")
ax_s.axhline(0, color="#52514e", lw=0.8)
ax_s.set_title("Broad US dollar index and franc against USD (% change)", loc="left", fontsize=10,
               fontweight="bold")
ax_s.set_xlim(0, H + 9)
ax_s.set_xticks(range(0, H + 1, 5))
ax_s.spines["bottom"].set_bounds(0, H)
ax_s.set_xlabel("Trading days after start of episode", fontsize=8.5)
ax_s.grid(axis="y", color="#e4e3df", lw=0.8)
style(ax_s)
fig_s.savefig(FIG_DIR / "safe_haven_chf_v2.pdf", bbox_inches="tight", metadata={"CreationDate": None})
plt.close(fig_s)
fig.text(0.02, 0.0,
         "Sources: Federal Reserve Board and CBOE via FRED; SNB; Japanese Ministry of Finance. USD: nominal broad "
         "dollar index (trade-weighted, 26 currencies); CHF, JPY: + = appreciation against USD.\nDay 0: last close "
         "before the episode (12 Sep 2008, 21 Feb 2020, 2 Apr 2025). JGB yields were capped by the Bank of Japan's "
         "yield curve control in 2020.",
         fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG_DIR / "safe_haven.png", dpi=300, bbox_inches="tight")
print("saved", FIG_DIR / "safe_haven.png")

# --- Appendix B: rolling VIX betas ----------------------------------------------------------
w = d.resample("W-FRI").last()
r = pd.DataFrame({"USD": 100 * np.log(w.DTWEXBGS).diff(),
                  "dVIX": w.VIXCLS.diff()}).dropna()
WIN = 104 # rolling window of 104 weeks = 2 years
beta = pd.DataFrame({c: r[c].rolling(WIN).cov(r.dVIX) / r.dVIX.rolling(WIN).var() for c in ["USD"]}).dropna()
print(beta.resample("YE").last().round(3).T.to_string())

fig, ax = plt.subplots(figsize=(8, 3.2))
# USD only: the CHF beta is distorted by the SNB minimum exchange rate (Sep 2011 - Jan 2015)
ax.plot(beta.index, beta["USD"], color=CUR_COLORS["USD"], lw=1.8)
ax.axhline(0, color="#52514e", lw=0.8)
for n, start in EPISODES.items():
    ax.axvline(pd.Timestamp(start), color="#d6d5d0", lw=0.8, zorder=0)
    ax.text(pd.Timestamp(start), 0.205, n, fontsize=7.5, color="#6b6a66", ha="center", va="bottom")
ax.set_ylim(-0.05, 0.2)
ax.set_xlim(beta.index[0], beta.index[-1])
ax.set_title("Rolling two-year beta of the broad dollar index on the VIX (% per VIX point)",
             loc="left", fontsize=10, fontweight="bold", pad=16)
ax.grid(axis="y", color="#e4e3df", lw=0.8)
style(ax)
fig.savefig(FIG_DIR / "safe_haven_beta.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "safe_haven_beta.pdf", bbox_inches="tight", metadata={"CreationDate": None})   # for LaTeX
print("saved", FIG_DIR / "safe_haven_beta.png")
