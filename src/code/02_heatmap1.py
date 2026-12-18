from pathlib import Path
import XX_load_data as ld
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

share_data = ld.load_share_data()


def eur_incl_legacy(df: pd.DataFrame) -> pd.DataFrame:
    """EUR + bonds still denominated in the euro's predecessor currencies.

    The BIS keeps pre-1999 DEM/FRF/... bonds under those currencies until they
    mature (5.7% of all international debt securities in 2001, ~0 by 2010), so
    EUR as reported starts too low and its gain since 2001 is overstated.
    """
    df = df.copy()
    df["EUR"] = df[["EUR", "EUR_legacy"]].sum(axis=1, min_count=1)
    return df


SERIES = {"Reserves": share_data["reserves_share"],
          "FX": share_data["fx_share"],
          "OTC interest rate derivatives": share_data["ir_share"],
          "International debt securities": eur_incl_legacy(share_data["debt_share"]),
          "Cross border bank claims": share_data["deposits_share"],
          }

CURRENCIES = ["USD", "EUR", "CNY", "JPY", "CHF"]

# Intersting for a time series set to 1960 for OTC IR derivatives (US, JPY, CHF)
YEARS = list(range(2001, 2026))


def to_annual(df: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    """Collapse a share series to one row per year in YEARS.

    Quarterly dates ("2006Q2") keep the last observation of each year;
    annual/triennial dates (2001) are used as-is. Nothing is filled in:
    years that fall between two surveys stay NaN and are returned as a
    separate list so the plot can label them.
    """
    years = df.index.astype(str).str[:4].astype(int)
    annual = df.groupby(years).last()
    no_survey = [y for y in YEARS
                 if annual.index.min() < y < annual.index.max() and y not in annual.index]
    return annual.reindex(YEARS), no_survey


# Change in currency share vs. the first year with data, in percentage points.
# Rows: (series, currency); columns: years.
base_year = YEARS[0]
deltas, no_survey, base_years = {}, {}, {}
for name, data in SERIES.items():
    annual, no_survey[name] = to_annual(data)
    # reindex: currencies a series doesn't report (e.g. CNY in bank claims) become NaN
    annual = annual.reindex(columns=CURRENCIES)
    # base = first year with data per currency: triennial series start at the
    # first survey in YEARS, COFER reports CNY only from 2016Q4
    base_years[name] = annual.notna().idxmax()[annual.notna().any()]
    deltas[name] = annual - annual.bfill().iloc[0]

df = pd.concat(deltas, axis=1).T
df.index.names = ["series", "currency"]
print(df.round(1))



# --- Plot: one panel per series, shared symmetric diverging scale ---------------
# Blue = share gained, red = share lost, gray = no change. Blue/red stays
# distinguishable for red-green colour-blind readers (unlike the old red/green).
cmap = LinearSegmentedColormap.from_list(
    "share_change",
    ["#7a1f14", "#d7553f", "#f2b8a8", "#f0efec", "#a9c8ee", "#2a78d6", "#14457f"],
)
cmap.set_bad("#e4e3df")  # missing data: light gray, hatched below

vmax = df.abs().max().max()  # symmetric limits so +x and -x get equal colour weight
LABEL_YEARS = YEARS[::5] + ([YEARS[-1]] if YEARS[-1] not in YEARS[::5] else [])

plt.rcParams.update({"font.family": "sans-serif", "font.size": 9})
fig, axes = plt.subplots(
    len(SERIES), 1, figsize=(13, 2.2 * len(SERIES)), sharex=True,
    gridspec_kw={"hspace": 0.45},
)

for ax, name in zip(axes, SERIES):
    panel = df.loc[name]
    sns.heatmap(
        panel, ax=ax, cmap=cmap, vmin=-vmax, vmax=vmax, center=0,
        annot=panel.round(0) + 0.0, fmt=".0f",  # "+ 0.0" turns -0 into 0 
        annot_kws={"fontsize": 7.5},
        linewidths=1, linecolor="white", cbar=False,
    )
    # Missing cells: years between two surveys get a "–" on a pale fill;
    # everything else is hatched so it reads as "no data", not "no change".
    for (r, c), missing in pd.DataFrame(panel.isna().values).stack().items():
        if not missing:
            continue
        if YEARS[c] in no_survey[name]:
            ax.add_patch(Rectangle((c, r), 1, 1, facecolor="#faf9f7",
                                       edgecolor="white", linewidth=1))
            ax.text(c + 0.5, r + 0.5, "–", ha="center", va="center",
                    fontsize=7.5, color="#9a9994")
        else:
            ax.add_patch(Rectangle((c, r), 1, 1, fill=False, hatch="///",
                                       edgecolor="#b5b4ae", linewidth=0))

    # Name the base year wherever it isn't YEARS[0]: in the title if the whole
    # panel shares it, otherwise next to the currency.
    bases = base_years[name]
    panel_base = bases.mode().iloc[0] if len(bases) else base_year
    title = name if panel_base == base_year else f"{name}  (base {panel_base})"
    ax.set_title(title, loc="left", fontsize=10, fontweight="bold", pad=4)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(length=0)
    ax.set_yticklabels(
        [f"{cur} (base {bases[cur]})" if cur in bases and bases[cur] != panel_base
         else cur for cur in panel.index],
        rotation=0,
    )

# fewer x labels: every 5th year plus the last one
axes[-1].set_xticks([YEARS.index(y) + 0.5 for y in LABEL_YEARS])
axes[-1].set_xticklabels(LABEL_YEARS, rotation=0)

cbar = fig.colorbar(axes[0].collections[0], ax=axes, shrink=0.5, pad=0.015)
cbar.set_label("Change in share since base year (pp)")
cbar.outline.set_visible(False)

fig.suptitle(f"Change in currency share since {base_year} (percentage points)",
             x=0.125, y=0.93, ha="left", fontsize=13, fontweight="bold")
fig.text(0.125, 0.07,
         "Sources: Reserves: IMF COFER (share of allocated reserves). FX and OTC interest rate "
         "derivatives: BIS Triennial Central Bank Survey (turnover in April).\n"
         "International debt securities: BIS International Debt Securities statistics (amounts "
         "outstanding). Cross-border bank claims: BIS Locational Banking Statistics.\n"
         "Hatched cells: no data.  –: no survey that year (FX and OTC IR derivatives "
         "come from the triennial BIS survey; values are not interpolated).\n"
         f"Changes are measured from {base_year}, or from the first year with data "
         "where marked “base”.\nInternational debt securities: EUR includes bonds still "
         "denominated in the euro's predecessor currencies (DEM, FRF, ITL, …).",
         fontsize=8, color="#52514e", va="top")

fig.savefig(Path(__file__).parents[2] / "figures" / "heatmap1.png",
            dpi=300, bbox_inches="tight")