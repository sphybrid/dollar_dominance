"""Figure 2 (Section 4): Is the decline in dollar reserves real, and who gained?

(a) USD share of allocated reserves, reported vs at constant exchange rates of the
    base quarter (variant (a) of 04_valuation.py: OTHC not revalued), with the period
    boundaries of the overview heatmap (2001Q4, 2008Q4, 2015Q4, latest).
(b) Change 2001Q4-latest by currency group, reported vs constant exchange rates.
    CNY (from 2016Q4), AUD and CAD (from 2012Q4) were part of "other currencies"
    before they were reported separately, so the nontraditional group is only
    comparable over the full period as a sum.

Tables (for Word: open the .html in Word or copy it from a browser; .csv for the numbers):
(1) results/reserves_shift_table: shares by currency group, 2019Q4 vs latest. 2019Q4 lies after
    AUD/CAD (2012Q4) and CNY (2016Q4) were first reported separately, so OTHC covers the same
    currencies at both dates.
(2) results/reserves_cny_table: renminbi vs US dollar share, reported and at constant exchange
    rates, at the first CNY observation (2016Q4), the CNY peak and the latest quarter.

Reads data/processed/reserves_share_constfx.csv (written by 04_valuation.py) and, for the dollar
holdings in USD trillion quoted on slide 5 of presentation_v2, data/processed/reserves.csv.
Output: figures/reserves_valuation.png (with notes) and reserves_valuation_paper.png;
reserves_valuation_slides.pdf and reserves_changes_slides.pdf (panels (a) and (b), for the
presentation);
results/reserves_shift_table.{html,csv} and results/reserves_cny_table.{html,csv}.
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Patch
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
FIG_DIR = ROOT / "figures"
df = pd.read_csv(ROOT / "data" / "processed" / "reserves_share_constfx.csv", header=[0, 1], index_col=0)
rep, const = df["reported"], df["constfx_a"]
LATEST = rep["USD"].dropna().index[-1]
POINTS = ["2001Q4", "2008Q4", "2015Q4", LATEST]

REPORTED_COLOR, CONST_COLOR = "#a5a4a0", "#1f77b4"   # grey = reported, USD blue = constant fx rate (as 04)

# --- numbers for the text --------------------------------------------------------------
print("USD share:", {p: (round(rep.loc[p, "USD"], 1), round(const.loc[p, "USD"], 1)) for p in POINTS})
for a, b in zip(POINTS[:-1], POINTS[1:]):
    print(f"  {a}-{b}: reported {rep.loc[b, 'USD'] - rep.loc[a, 'USD']:+.1f}, "
          f"constant {const.loc[b, 'USD'] - const.loc[a, 'USD']:+.1f}")

GROUPS = {"US dollar": ["USD"],
          "Traditional\n(EUR, JPY, GBP, CHF)": ["EUR", "JPY", "GBP", "CHF"],
          "Nontraditional\n(CNY, AUD, CAD, other)": ["CNY", "AUD", "CAD", "OTHC"]}


def change(x: pd.DataFrame, cols, a="2001Q4", b=LATEST) -> float:
    return x.loc[b, cols].sum(min_count=1) - x.loc[a, cols].fillna(0).sum()


changes = {g: (change(rep, c), change(const, c)) for g, c in GROUPS.items()}
cny_first = rep["CNY"].dropna().index[0]
changes[f"of which CNY\n(since {cny_first})"] = (rep.loc[LATEST, "CNY"] - rep.loc[cny_first, "CNY"],
                                                const.loc[LATEST, "CNY"] - const.loc[cny_first, "CNY"])
for g, (r, c) in changes.items():
    print(f"  {g.replace(chr(10), ' '):45s} reported {r:+.1f}  constant {c:+.1f}")
print("CNY peak (reported):", rep["CNY"].idxmax(), round(rep["CNY"].max(), 2),
      "| change peak-latest at constant FX:", round(const.loc[LATEST, "CNY"] - const.loc[rep["CNY"].idxmax(), "CNY"], 1))
print("OTHC:", {q: round(rep.loc[q, "OTHC"], 1) for q in ["2019Q4", LATEST]})
# dollar holdings in USD trillion: a smaller share of a growing pie (presentation_v2, slide 5)
usd_holdings = pd.read_csv(ROOT / "data" / "processed" / "reserves.csv", index_col=0)["USD"] / 1e6
print(f"USD holdings (USD tn): 2015Q4 {usd_holdings['2015Q4']:.1f}, {LATEST} {usd_holdings[LATEST]:.1f}")

# --- plot ---------------------------------------------------------------------------
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.32})


def qdate(q: str) -> float:
    return int(q[:4]) + (int(q[-1]) - 0.5) / 4


x = [qdate(q) for q in rep.index]


def draw_usd_share(ax, title):
    """Panel (a): USD share at reported and constant exchange rates (also used for the slides)."""
    ax.plot(x, rep["USD"], color=REPORTED_COLOR, lw=1.6, label="Reported (current exchange rates)")
    ax.plot(x, const["USD"], color=CONST_COLOR, lw=2.2, label=f"Constant exchange rates ({LATEST})")
    for p in POINTS[1:-1]:
        ax.axvline(qdate(p), color="#d6d5d0", lw=0.8, zorder=0)
    for a, b in zip(POINTS[:-1], POINTS[1:]):
        mid = (qdate(a) + qdate(b)) / 2
        ax.text(mid, 76.0, f"{rep.loc[b, 'USD'] - rep.loc[a, 'USD']:+.1f}", ha="center", fontsize=8.5,
                color="#6b6a66")
        ax.text(mid, 74.7, f"{const.loc[b, 'USD'] - const.loc[a, 'USD']:+.1f}", ha="center", fontsize=8.5,
                color=CONST_COLOR, fontweight="bold")
    ax.text(1998.6, 76.0, "pp, reported", fontsize=7, color="#6b6a66", ha="left")
    ax.text(1998.6, 74.7, "pp, constant", fontsize=7, color=CONST_COLOR, ha="left")
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
    ax.set_xlim(1998.5, qdate(LATEST) + 0.5)
    ax.set_ylim(54, 77)
    ax.legend(loc="lower left", frameon=False, fontsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis="y", color="#e4e3df", lw=0.8)
    ax.set_axisbelow(True)


draw_usd_share(ax1, "(a) USD share of allocated FX reserves (%)")

def draw_changes(ax: Axes, title: str) -> None:
    """Panel (b): change in share by currency group, reported and at constant rates (also for the slides)."""
    labels = list(changes)
    h = 0.36
    for i, g in enumerate(labels):
        r, c = changes[g]
        ax.barh(i - h / 2 - 0.02, r, h, color=REPORTED_COLOR)
        ax.barh(i + h / 2 + 0.02, c, h, color=CONST_COLOR)
        for val, off, col, wt in [(r, -h / 2 - 0.02, "#6b6a66", "normal"), (c, h / 2 + 0.02, CONST_COLOR, "bold")]:
            ax.text(val + (0.3 if val >= 0 else -0.3), i + off, f"{val:+.1f}", va="center",
                    ha="left" if val >= 0 else "right", fontsize=8.5, color=col, fontweight=wt)
    ax.axvline(0, color="#52514e", lw=0.8)
    ax.set_yticks(list(range(len(labels))), labels, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(-19, 14)
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
    ax.legend(handles=[Patch(color=REPORTED_COLOR, label="Reported"), Patch(color=CONST_COLOR, label="Constant exchange rates")],
              loc="upper center", bbox_to_anchor=(0.45, -0.08), ncol=2, frameon=False, fontsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis="x", color="#e4e3df", lw=0.8)
    ax.set_axisbelow(True)


draw_changes(ax2, f"(b) Change in share, 2001Q4–{LATEST} (pp)")

for ax in (ax1, ax2):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
ax1.grid(axis="y", color="#e4e3df", lw=0.8)
ax2.grid(axis="x", color="#e4e3df", lw=0.8)
ax1.set_axisbelow(True); ax2.set_axisbelow(True)

fig.savefig(FIG_DIR / "reserves_valuation_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "reserves_valuation_paper.pdf", bbox_inches="tight", metadata={"CreationDate": None})   # for LaTeX

# Panel (a) on its own, for the presentation (presentation/presentation.tex in the paper repository)
fig_s, ax_s = plt.subplots(figsize=(6.2, 4.2))
draw_usd_share(ax_s, "USD share of allocated FX reserves (%)")
fig_s.savefig(FIG_DIR / "reserves_valuation_slides.pdf", bbox_inches="tight", metadata={"CreationDate": None})
plt.close(fig_s)
# Panel (b) on its own, for the presentation
fig_s, ax_s = plt.subplots(figsize=(6.2, 3.6))
draw_changes(ax_s, f"Change in share of FX reserves, 2001Q4–{LATEST} (pp)")
fig_s.savefig(FIG_DIR / "reserves_changes_slides.pdf", bbox_inches="tight", metadata={"CreationDate": None})
plt.close(fig_s)
fig.text(0.02, -0.03,
         f"Source: IMF COFER (share of allocated reserves); BIS end-of-quarter exchange rates. Constant exchange rates: "
         f"holdings revalued at the rates of {LATEST}; other currencies (OTHC) not revalued.\nPanel (a): changes over "
         "the periods of Figure 1. Panel (b): CNY (from 2016Q4), AUD and CAD (from 2012Q4) were part of other "
         "currencies before, so the nontraditional group is comparable only as a sum.",
         fontsize=7.5, color="#52514e", va="top")
fig.savefig(FIG_DIR / "reserves_valuation.png", dpi=300, bbox_inches="tight")
print("saved", FIG_DIR / "reserves_valuation.png")


# --- tables ------------------------------------------------------------------------------
# (1) who gained from the dollar's decline since 2019 (reported shares)
START = "2019Q4"
SHIFT_ROWS = {"US dollar": ["USD"],
              "Traditional (EUR, JPY, GBP, CHF)": ["EUR", "JPY", "GBP", "CHF"],
              "Nontraditional (AUD, CAD, CNY, other)": ["AUD", "CAD", "CNY", "OTHC"],
              "Australian dollar": ["AUD"], "Canadian dollar": ["CAD"],      # components of the
              "Renminbi": ["CNY"], "Other currencies": ["OTHC"]}             # nontraditional group
shift = pd.DataFrame({START: [rep.loc[START, c].sum() for c in SHIFT_ROWS.values()],
                      LATEST: [rep.loc[LATEST, c].sum() for c in SHIFT_ROWS.values()]}, index=list(SHIFT_ROWS))
shift["Change (pp)"] = shift[LATEST] - shift[START]
ld.save_table(shift, "reserves_shift_table",
           f"Currency shares of global foreign exchange reserves, {START} and {LATEST}",
           f"Note: Shares of allocated foreign exchange reserves in percent, at current exchange rates. "
           f"The Australian and Canadian dollars (from 2012Q4) and the renminbi (from 2016Q4) are reported "
           f"separately in COFER, so “other currencies” covers the same currencies in {START} and {LATEST}. "
           f"Source: IMF COFER; own calculations.",
           indented=["Australian dollar", "Canadian dollar", "Renminbi", "Other currencies"])

# (2) renminbi vs dollar: since first reported and since the CNY peak, reported and constant FX
cny_peak = rep["CNY"].idxmax()
cny = pd.DataFrame({f"{label}, {measure}": x.loc[[cny_first, cny_peak, LATEST], cur].values
                    for label, cur in [("Renminbi", "CNY"), ("US dollar", "USD")]
                    for measure, x in [("reported", rep), ("constant exchange rates", const)]},
                   index=[f"{cny_first}\n(first reported)", f"{cny_peak}\n(renminbi peak)", LATEST]).T
cny[f"Change since\n{cny_first} (pp)"] = cny.iloc[:, 2] - cny.iloc[:, 0]
cny[f"Change since\n{cny_peak} (pp)"] = cny.iloc[:, 2] - cny.iloc[:, 1]
ld.save_table(cny, "reserves_cny_table",
           f"Renminbi and US dollar shares of global foreign exchange reserves, {cny_first}–{LATEST}",
           f"Note: Shares of allocated foreign exchange reserves in percent. Constant exchange rates: holdings "
           f"revalued at the BIS end-of-quarter exchange rates of {LATEST}, so both measures coincide in {LATEST}; "
           f"other currencies are not revalued. The renminbi is reported separately in COFER from {cny_first}; "
           f"{cny_peak} is the peak of its reported share. Source: IMF COFER; BIS; own calculations.")
