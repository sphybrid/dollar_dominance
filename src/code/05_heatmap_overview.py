"""Figure 1 (Section 3.2) and Figure B1: latest share and change by period, by function of money.

Rows: indicators grouped by function of money (Table B1 of the paper).
Column blocks: one per currency with the latest share (neutral) and the change in
percentage points over three periods (red = loss, green = gain):
2001-2008 (pre-GFC), 2008-2015 (GFC and euro crisis), 2015-latest (RMB in the SDR
basket 2016, sanctions on Russia 2022). Triennial BIS data use the survey years
2001, 2007, 2016 and 2025.

Export invoicing (Boz et al. ICPD 2.0) is aggregated so that it is comparable with
the global aggregates in the other rows:
  * chain-linked: each period's change uses every economy that reports at both ends
    of that period, so no data are discarded and no change is driven by sample
    composition;
  * export-weighted: economies are weighted by their goods exports (IMF IMTS, USD),
    averaged over the two end years of the period; the latest level is weighted by
    exports in the latest year;
  * euro-area members (as of 2023) are excluded: their EUR invoicing is partly
    home-currency invoicing and jumps on euro adoption.

Outputs: figures/heatmap_overview.png (USD, EUR, CNY, JPY, CHF; with notes) and
figures/heatmap_overview_paper.png (USD, EUR, CNY; notes go into the paper);
figures/heatmap_overview_slides.{png,pdf} (USD only, for the presentation);
figures/heatmap_usd_v2.pdf (USD only, without the OTC IR derivatives row, for presentation V2).
figures/invoicing_russia_paper.{png,pdf} (Figure B2: Russia's invoicing currencies and the contribution
of each economy to the change in the USD and renminbi invoicing shares since 2015) and
results/invoicing_contributions.csv (all economies).
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
FIG_DIR = ROOT / "figures"
WEIGHTS = ROOT / "data" / "processed" / "exports_invoicing_weights.csv"   # from 01_download.py

PERIOD_STARTS = (2001, 2008, 2015)   # the last period ends at the latest observation
TRIENNIAL = (2001, 2007, 2016)       # nearest BIS survey years
PERIODS = ["2001–08", "2008–15", "2015–latest"]
INV_YEARS = (2001, 2008, 2015, 2023)  # 2024 has only 9 reporters
EURO_AREA = {"AUT", "BEL", "CYP", "DEU", "ESP", "EST", "FIN", "FRA", "GRC", "HRV",
             "IRL", "ITA", "LTU", "LUX", "LVA", "MLT", "NLD", "PRT", "SVK", "SVN"}

s = ld.load_share_data()


# --- generic indicator from a share table (rows = periods, columns = currencies) -------
def at_year(df: pd.DataFrame, year: int) -> pd.Series:
    years = df.index.astype(str).str[:4].astype(int)
    rows = df[years == year]
    return rows.iloc[-1] if len(rows) else pd.Series(dtype=float)


def indicator(df: pd.DataFrame, starts, currencies) -> dict:
    """Latest share and changes over the three periods for every currency.

    A change is shown only if the currency is reported at both ends of the period.
    Exception: if a currency is first reported within the last period (CNY in COFER
    from 2016Q4), the change is measured from its first report and flagged.
    """
    last = df[df["USD"].notna()].iloc[-1]
    pts = [at_year(df, y) for y in starts] + [last]
    label = str(last.name)[:6] if "Q" in str(last.name) else str(last.name)[:4]
    out = {"latest_label": label}
    for cur in currencies:
        if cur not in df.columns or df[cur].notna().sum() == 0:
            out[cur], out[cur + "_flag"] = [np.nan] * 4, [False] * 4
            continue
        vals = [p.get(cur, np.nan) for p in pts]
        deltas, flags = [], []
        for k, (a, b) in enumerate(zip(vals[:-1], vals[1:])):
            if pd.isna(a) and not pd.isna(b) and k == len(starts) - 1:
                first = df[cur].dropna()
                deltas.append(b - first.iloc[0]); flags.append(True)
            else:
                deltas.append(b - a if not (pd.isna(a) or pd.isna(b)) else np.nan); flags.append(False)
        out[cur], out[cur + "_flag"] = [vals[-1]] + deltas, [False] + flags
    return out


# --- export invoicing: chain-linked, export-weighted ---------------------------------
inv = s["invoicing_share"]["Export"]
inv = inv[~inv.index.get_level_values("country").isin(EURO_AREA)]
INV = {cur: inv[cur].unstack("country") for cur in ["USD", "EUR", "CNY"]}
for cur in INV:
    INV[cur].index = INV[cur].index.astype(str).astype(int)
# Annual goods exports (USD, IMF IMTS) of all invoicing economies; keep the non-euro-area ones
W = pd.read_csv(WEIGHTS, index_col=0)
W = W[W.columns.intersection(INV["USD"].columns)]
print("Invoicing economies without IMTS exports (dropped):", sorted(set(INV["USD"].columns) - set(W.columns)))


def inv_share(cur: str) -> pd.DataFrame:
    """Country shares for `cur`; CNY not reported by a USD reporter counts as 0."""
    x = INV[cur].reindex(columns=INV["USD"].columns)
    if cur == "CNY":
        x = x.where(x.notna() | INV["USD"].isna(), 0.0)
    return x


def wmean(values: pd.Series, weights: pd.Series) -> float:
    ok = values.notna() & weights.notna()
    return float((values[ok] * weights[ok]).sum() / weights[ok].sum())


INV_N = {}


def invoicing_indicator(currencies) -> dict:
    out = {"latest_label": str(INV_YEARS[-1])}
    for cur in currencies:
        if cur not in INV:
            out[cur], out[cur + "_flag"] = [np.nan] * 4, [False] * 4
            continue
        x = inv_share(cur)
        w_last = W.loc[INV_YEARS[-1]].reindex(x.columns)
        rep = x.loc[INV_YEARS[-1]].notna() & w_last.notna()
        level = wmean(x.loc[INV_YEARS[-1]][rep], w_last[rep])
        INV_N[(cur, "latest")] = int(rep.sum())
        deltas = []
        for a, b in zip(INV_YEARS[:-1], INV_YEARS[1:]):
            w = (W.loc[a].reindex(x.columns) + W.loc[b].reindex(x.columns)) / 2
            both = x.loc[a].notna() & x.loc[b].notna() & w.notna()
            INV_N[(cur, f"{a}-{b}")] = int(both.sum())
            deltas.append(wmean((x.loc[b] - x.loc[a])[both], w[both]) if both.sum() else np.nan)
        out[cur], out[cur + "_flag"] = [level] + deltas, [False] * 4
    return out


def inv_change(cur: str, a: int, b: int, drop: tuple[str, ...] = ()) -> tuple[float, int]:
    """Export-weighted change of `cur` in export invoicing from a to b (pp), as in
    invoicing_indicator(), optionally without the economies in `drop`."""
    x = inv_share(cur).drop(columns=[c for c in drop if c in INV["USD"].columns])
    w = (W.loc[a].reindex(x.columns) + W.loc[b].reindex(x.columns)) / 2
    both = x.loc[a].notna() & x.loc[b].notna() & w.notna()
    return wmean((x.loc[b] - x.loc[a])[both], w[both]), int(both.sum())


# Paper (Section 3.2) and presentation (slide 4): the change since 2015 is almost entirely Russia
a, b = INV_YEARS[-2], INV_YEARS[-1]
for cur in ["USD", "CNY"]:
    (d_all, n_all), (d_xru, n_xru) = inv_change(cur, a, b), inv_change(cur, a, b, drop=("RUS",))
    print(f"Export invoicing {cur} {a}-{b}: {d_all:+.2f} pp (N={n_all}); without Russia {d_xru:+.2f} pp "
          f"(N={n_xru}); Russia's part {d_all - d_xru:+.2f} pp")


# --- Figure B2: Russia's role in the change in export invoicing -------------------------
def inv_contributions(cur: str, a: int, b: int) -> pd.DataFrame:
    """Contribution of every economy to inv_change(cur, a, b) in pp: export weight times the
    change in the economy's own invoicing share. The contributions sum to the total change."""
    x = inv_share(cur)
    w = (W.loc[a].reindex(x.columns) + W.loc[b].reindex(x.columns)) / 2
    both = x.loc[a].notna() & x.loc[b].notna() & w.notna()
    out = pd.DataFrame({"share_start": x.loc[a][both], "share_end": x.loc[b][both],
                        "weight_pct": 100 * w[both] / w[both].sum()})
    out["contribution_pp"] = (out["share_end"] - out["share_start"]) * out["weight_pct"] / 100
    assert abs(out["contribution_pp"].sum() - inv_change(cur, a, b)[0]) < 1e-9
    return out


INV_COLORS = {"USD": "#1f77b4", "EUR": "#2ca02c", "CNY": "#ff7f0e", "Home": "#7a7974"}   # as in 06
COUNTRY_NAMES = {"RUS": "Russia", "GBR": "United Kingdom", "JPN": "Japan", "AUS": "Australia",
                 "KOR": "South Korea"}


def plot_russia(filename="invoicing_russia_paper.png", n_top=5):
    """(a) Invoicing currencies of Russia's exports; (b) contributions of the economies with the
    largest absolute contribution to the change in the USD share, all others summed."""
    con = {cur: inv_contributions(cur, a, b) for cur in ["USD", "CNY"]}
    pd.concat(con, names=["currency"]).round(4).to_csv(ROOT / "results" / "invoicing_contributions.csv")
    c = pd.DataFrame({cur: d["contribution_pp"] for cur, d in con.items()})
    top = c["USD"].abs().sort_values(ascending=False).index[:n_top]
    table = pd.concat([c.sum().to_frame(f"All {len(c)} economies").T, c.loc[top].rename(index=COUNTRY_NAMES),
                       c.drop(top).sum().to_frame(f"Other {len(c) - n_top} economies").T])
    print(table.round(2).to_string())

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1, 1], "wspace": 0.72})
    rus = s["invoicing_share"]["Export"].xs("RUS", level="country")
    rus.index = rus.index.astype(str).astype(int)
    rus = rus[rus["USD"].notna()]
    print(rus.round(1).to_string())
    end = rus.index[-1]
    for cur, name, dy in [("USD", "USD", -1.2), ("EUR", "EUR", 0), ("CNY", "CNY", 1.2), ("Home", "Rouble", 0)]:
        y = rus[cur].dropna()
        ax1.plot(y.index, y, color=INV_COLORS[cur], lw=2, clip_on=False, zorder=3)
        ax1.text(end + 0.3, y.iloc[-1] + dy, f"{name} {y.iloc[-1]:.1f}%", va="center", fontsize=8.5, color="#1f1e1c")
    ax1.axvline(2022, color="#9a9994", lw=0.8, ls="--")
    ax1.text(2021.85, 97, "reserves frozen (2022)", ha="right", va="center", fontsize=8, color="#52514e")
    ax1.set(xlim=(rus.index[0], end), ylim=(0, 100), ylabel="% of Russia's goods exports")
    ax1.set_xticks(range(2008, end + 1, 3))
    ax1.grid(axis="y", color="#e4e3df", lw=0.8)
    ax1.set_title("(a) Invoicing currencies of Russia's exports", loc="left", fontsize=10)

    h = 0.36
    for k, (label, r) in enumerate(table.iterrows()):
        for cur, off in [("USD", -h / 2 - 0.02), ("CNY", h / 2 + 0.02)]:
            v = round(r[cur], 2) + 0.0
            ax2.barh(k + off, v, height=h, color=INV_COLORS[cur])
            ax2.text(v + (0.06 if v >= 0 else -0.06), k + off, f"{v:+.2f}".replace("-", "−"), va="center",
                     ha="left" if v >= 0 else "right", fontsize=7.5, color="#3d3d3a")
    ax2.axhline(0.5, color="#bdbcb7", lw=0.8)
    ax2.axvline(0, color="#52514e", lw=0.8)
    ax2.set_yticks(range(len(table)), table.index)
    ax2.get_yticklabels()[0].set_fontweight("bold")
    ax2.set(xlim=(-3.6, 2.8), ylim=(len(table) - 0.45, -0.55), xlabel="percentage points")
    ax2.grid(axis="x", color="#e4e3df", lw=0.8)
    ax2.tick_params(axis="y", length=0)
    ax2.legend(handles=[Rectangle((0, 0), 1, 1, color=INV_COLORS["USD"], label="USD share"),
                        Rectangle((0, 0), 1, 1, color=INV_COLORS["CNY"], label="CNY share")],
               frameon=False, fontsize=8.5, loc="center left", bbox_to_anchor=(0, 0.42))
    ax2.set_title(f"(b) Contributions to the change, {a}–{b}", loc="left", fontsize=10)
    for ax in (ax1, ax2):
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    ax2.spines["left"].set_visible(False)
    fig.savefig(FIG_DIR / filename, dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / filename.replace(".png", ".pdf"), bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)
    print("saved", FIG_DIR / filename)


def rows(currencies):
    debt = s["debt_share"].copy()
    debt["EUR"] = debt[["EUR", "EUR_legacy"]].sum(axis=1, min_count=1)
    return [
        ("Store of value", "Official", "FX reserves", indicator(s["reserves_share"], PERIOD_STARTS, currencies)),
        ("Store of value", "Private", "Int. debt securities", indicator(debt, PERIOD_STARTS, currencies)),
        ("Store of value", "Private", "Cross-border bank claims", indicator(s["deposits_share"], PERIOD_STARTS, currencies)),
        ("Medium of exchange", "Private", "FX turnover", indicator(s["fx_share"], TRIENNIAL, currencies)),
        ("Unit of account", "Private", "Export invoicing", invoicing_indicator(currencies)),
        ("Unit of account", "Private", "OTC IR derivatives", indicator(s["ir_share"], TRIENNIAL, currencies)),
    ]


# --- plot ----------------------------------------------------------------------------
# Diverging red-green with a neutral grey midpoint; the poles differ clearly in
# lightness and every cell carries its value, so the figure also reads in greyscale.
CMAP = LinearSegmentedColormap.from_list(
    "red_blue", ["#7a1f14", "#d7553f", "#f2b8a8", "#f0efec", "#a9c8ee", "#2a78d6", "#14457f"])
VMAX = 12
SUB = ["Latest"] + PERIODS


def plot(currencies, filename, notes: str | None):
    table = rows(currencies)
    n_r, block, gap = len(table), len(SUB), 0.35
    width = len(currencies) * block + (len(currencies) - 1) * gap
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(2.6 * len(currencies) + 2.4, 0.5 * n_r + 1.5))
    for k, cur in enumerate(currencies):
        x0 = k * (block + gap)
        ax.text(x0 + block / 2, -1.25, cur, ha="center", va="bottom", fontsize=10, fontweight="bold")
        for j, head in enumerate(SUB):
            ax.text(x0 + j + 0.5, -0.12, head.replace("–", "–\n") if j else "Latest\n(%)",
                    ha="center", va="bottom", fontsize=7, color="#3d3c39")
        for i, (*_, r) in enumerate(table):
            for j in range(block):
                v, x = r[cur][j], x0 + j
                if pd.isna(v):
                    ax.add_patch(Rectangle((x, i), 1, 1, fill=False, hatch="///",
                                           edgecolor="#c9c8c3", linewidth=0))
                    continue
                v = round(v, 1) + 0.0  # avoid "-0.0"
                if j == 0:
                    ax.add_patch(Rectangle((x, i), 1, 1, facecolor="#ffffff", edgecolor="#e4e3df", linewidth=0.8))
                    ax.text(x + 0.5, i + 0.5, f"{v:.1f}", ha="center", va="center", fontsize=8.5)
                else:
                    ax.add_patch(Rectangle((x, i), 1, 1,
                                           facecolor=CMAP((np.clip(v, -VMAX, VMAX) + VMAX) / (2 * VMAX)),
                                           edgecolor="white", linewidth=1.5))
                    star = "*" if r[cur + "_flag"][j] else ""
                    ax.text(x + 0.5, i + 0.5, f"{v:+.1f}{star}", ha="center", va="center", fontsize=8,
                            fontweight="bold", color="white" if abs(v) > 0.6 * VMAX else "#1f1e1c")
    for i, (fn, use, name, r) in enumerate(table):
        ax.text(-0.15, i + 0.4, name, ha="right", va="center", fontsize=8.5)
        ax.text(-0.15, i + 0.75, f"{use} · latest {r['latest_label']}", ha="right", va="center",
                fontsize=6.5, color="#7a7974")
    groups = {}
    for i, (fn, *_) in enumerate(table):
        groups.setdefault(fn, []).append(i)
    for fn, idx in groups.items():
        a, b = min(idx), max(idx) + 1
        ax.plot([-3.3, -3.3], [a + 0.1, b - 0.1], color="#52514e", lw=1.1, clip_on=False)
        ax.text(-3.45, (a + b) / 2, fn.replace(" of ", "\nof "), ha="right", va="center",
                fontsize=8.5, fontweight="bold", clip_on=False)
        if b < n_r:
            ax.plot([-3.15, width], [b, b], color="#bdbcb7", lw=0.8, clip_on=False)
    ax.set_xlim(-0.1, width)
    ax.set_ylim(n_r, -1.4)
    ax.axis("off")
    if notes:
        fig.text(0.02, -0.02, notes, fontsize=7, color="#52514e", va="top")
    fig.savefig(FIG_DIR / filename, dpi=300, bbox_inches="tight")
    if filename.endswith(("_paper.png", "_slides.png")):     # vector version for LaTeX
        fig.savefig(FIG_DIR / filename.replace(".png", ".pdf"), bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)
    for *_, name, r in table:
        print(f"  {name:26s} {r['latest_label']:7s}",
              {c: [None if pd.isna(v) else round(v, 1) for v in r[c]] for c in currencies})
    print("saved", FIG_DIR / filename)


def plot_usd_v2(filename="heatmap_usd_v2.pdf"):
    """Presentation V2 (presentation/presentation_v2.tex): USD block without the OTC IR derivatives
    row (its turnover is driven by benchmark reform and the OTC-vs-exchange shift, not by currency
    status; the row stays in the backup), larger type, reserves row framed."""
    table = [t for t in rows(["USD"]) if t[2] != "OTC IR derivatives"]
    n_r, block = len(table), len(SUB)
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(4.9, 0.5 * n_r + 1.0))
    for j, head in enumerate(SUB):
        ax.text(j + 0.5, -0.12, head.replace("–", "–\n") if j else "Latest\n(%)",
                ha="center", va="bottom", fontsize=7.5, color="#3d3c39")
    for i, (_, use, name, r) in enumerate(table):
        for j in range(block):
            v = r["USD"][j]
            if pd.isna(v):
                ax.add_patch(Rectangle((j, i), 1, 1, fill=False, hatch="///", edgecolor="#c9c8c3", linewidth=0))
                continue
            v = round(v, 1) + 0.0  # avoid "-0.0"
            if j == 0:
                ax.add_patch(Rectangle((j, i), 1, 1, facecolor="#ffffff", edgecolor="#e4e3df", linewidth=0.8))
                ax.text(j + 0.5, i + 0.5, f"{v:.1f}", ha="center", va="center", fontsize=9.5)
            else:
                ax.add_patch(Rectangle((j, i), 1, 1, facecolor=CMAP((np.clip(v, -VMAX, VMAX) + VMAX) / (2 * VMAX)),
                                       edgecolor="white", linewidth=1.5))
                star = "*" if r["USD_flag"][j] else ""
                ax.text(j + 0.5, i + 0.5, f"{v:+.1f}{star}".replace("-", "−"), ha="center", va="center",
                        fontsize=9, fontweight="bold", color="white" if abs(v) > 0.6 * VMAX else "#1f1e1c")
        ax.text(-0.15, i + 0.4, name, ha="right", va="center", fontsize=9.5)
        ax.text(-0.15, i + 0.76, f"{use} · latest {r['latest_label']}", ha="right", va="center",
                fontsize=7, color="#7a7974")
    # reserves row (first row): the largest and most persistent decline
    ax.add_patch(Rectangle((-2.6, 0.02), block + 2.6, 0.96, fill=False, edgecolor="#1f5494", linewidth=1.8,
                           clip_on=False))
    groups = {}
    for i, (fn, *_) in enumerate(table):
        groups.setdefault(fn, []).append(i)
    for fn, idx in groups.items():
        a, b = min(idx), max(idx) + 1
        ax.plot([-3.45, -3.45], [a + 0.1, b - 0.1], color="#52514e", lw=1.1, clip_on=False)
        ax.text(-3.6, (a + b) / 2, fn.replace(" of ", "\nof "), ha="right", va="center",
                fontsize=9, fontweight="bold", clip_on=False)
        if b < n_r:
            ax.plot([-3.3, block], [b, b], color="#bdbcb7", lw=0.8, clip_on=False)
    ax.set_xlim(-0.1, block)
    ax.set_ylim(n_r, -1.0)
    ax.axis("off")
    fig.savefig(FIG_DIR / filename, bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)
    print("saved", FIG_DIR / filename)


plot(["USD", "EUR", "CNY"], "heatmap_overview_paper.png", notes=None)
# Figure B1 in the paper: all five currencies, notes in the LaTeX caption
plot(["USD", "EUR", "CNY", "JPY", "CHF"], "heatmap_overview_full_paper.png", notes=None)
# Presentation (presentation/presentation.tex in the paper repository): the dollar only
plot(["USD"], "heatmap_overview_slides.png", notes=None)
plot_usd_v2()          # presentation V2 (presentation/presentation_v2.tex)
plot_russia()          # Figure B2: Russia and the change in export invoicing
n = INV_N
plot(["USD", "EUR", "CNY", "JPY", "CHF"], "heatmap_overview.png", notes=(
    "Change in share in percentage points (blue: gain, red: loss); hatched: not reported. FX turnover and OTC "
    "interest rate derivatives: BIS Triennial Survey years 2001, 2007, 2016, 2025;\nFX turnover shares sum to "
    "200%. * change since first report (CNY in reserves, 2016Q4). Int. debt securities: EUR incl. predecessor "
    "currencies.\nExport invoicing: export-weighted, chain-linked; economies outside the euro area reporting at "
    f"both ends of each period (USD: {n[('USD', '2001-2008')]}, {n[('USD', '2008-2015')]}, "
    f"{n[('USD', '2015-2023')]}; latest level: {n[('USD', 'latest')]}).\n"
    "Sources: IMF COFER, IMTS; BIS IDS, LBS, Triennial Survey; Boz et al. (2025)."))
print("Invoicing sample sizes:", INV_N)
