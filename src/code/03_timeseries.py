from pathlib import Path
import XX_load_data as ld
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

share_data = ld.load_share_data()

SERIES = {"Reserves": share_data["reserves_share"],
          "FX": share_data["fx_share"],
          "OTC interest rate derivatives": share_data["ir_share"],
          "International debt securities": share_data["debt_share"],
          "Cross border bank claims": share_data["deposits_share"],
          # trade invoicing and import/export shares have their own functions below
          }

print(SERIES['Reserves'].index)


# fixed colour per currency so a currency looks the same in every figure
# (USD/CNY/EUR/JPY/CHF match matplotlib's default colour order)
CURRENCY_COLORS = {"USD": "C0", "CNY": "C1", "EUR": "C2", "JPY": "C3",
                   "CHF": "C4", "GBP": "C5", "KRW": "C6"}


def to_dates(idx):
    s = idx.astype(str)
    return pd.PeriodIndex(s, freq="Q" if s.str.contains("Q").any() else "Y").to_timestamp()


def subplots_timeseries(series_dict, currencies, years):
    num_series = len(series_dict)
    fig, axes = plt.subplots(num_series, 1, figsize=(10, 2.5 * num_series), sharex=True)
    for ax, (series_name, data) in zip(axes, series_dict.items()):
        dates = to_dates(data.index)
        for currency in [c for c in currencies if c in data.columns]:
            ax.plot(dates, data[currency], color=CURRENCY_COLORS[currency], label=currency)
        ax.set_title(f"{series_name} Share Over Time")
        ax.set_ylabel("Share (%)")
        # same spot in every panel: just outside the top-right corner
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
        ax.grid(True)
    # labelled tick every 5 years, small unlabelled tick every year
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(5))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].xaxis.set_minor_locator(mdates.YearLocator(1))
    axes[-1].set_xlim(pd.Timestamp(years[0], 1, 1), pd.Timestamp(years[-1], 12, 31))
    axes[-1].set_xlabel("Year")
    fig.text(0.02, -0.01, "Source: IMF, BIS. China is not covered in cross-border bank claims."
             , fontsize=8, color="#52514e")
    plt.tight_layout()
    fig.savefig(Path(__file__).parents[2] / "figures" / "timeseries.png",
                dpi=300, bbox_inches="tight")





CURRENCIES = ["USD", "CNY", "EUR", "JPY", "CHF"]
YEARS = list(range(1992, 2026))

subplots_timeseries(SERIES, CURRENCIES, YEARS)


# --- One figure per series ----------------------------------------------------------
# Same content as the panels of timeseries.png, each as its own figure with a title,
# a subtitle stating the measure, a legend and a footnote on source and data coverage.
FIG_DIR = Path(__file__).parents[2] / "figures"
NOTE_COLOR = "#52514e"


def plot_share_series(data, title, subtitle, note, filename, years,
                      currencies=CURRENCIES, marker=None, labels=None, styles=None):
    """Plot currency shares of one series as a stand-alone figure.

    marker: e.g. "o" for survey data, so the observed years are visible
    and the connecting lines read as interpolation between surveys.
    labels: {column: legend label} where the label differs from the column name.
    styles: {column: plot kwargs} to override colour, line style, ... per line.
    """
    labels, styles = labels or {}, styles or {}
    fig, ax = plt.subplots(figsize=(10, 4.5))
    dates = to_dates(data.index)
    for cur in [c for c in currencies if c in data.columns]:
        kwargs = {"color": CURRENCY_COLORS.get(cur), "marker": marker, "markersize": 4}
        ax.plot(dates, data[cur], label=labels.get(cur, cur), **(kwargs | styles.get(cur, {})))
    fig.suptitle(title, x=0.02, ha="left", fontsize=13, fontweight="bold")
    ax.set_title(subtitle, loc="left", fontsize=10, color=NOTE_COLOR)
    ax.set_ylabel("Share (%)")
    ax.set_ylim(bottom=0)
    ax.grid(True)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    ax.xaxis.set_major_locator(mdates.YearLocator(5))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.xaxis.set_minor_locator(mdates.YearLocator(1))
    ax.set_xlim(pd.Timestamp(years[0], 1, 1), pd.Timestamp(years[-1], 12, 31))
    ax.set_xlabel("Year")
    plt.tight_layout()
    fig.text(0.02, -0.01, note, fontsize=8, color=NOTE_COLOR, va="top", linespacing=1.5)
    fig.savefig(FIG_DIR / filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_reserves(data, years=list(range(1999, 2026))):
    plot_share_series(
        data, "Currency composition of official foreign exchange reserves",
        "Share of allocated reserves (%), quarterly",
        "Source: IMF, Currency Composition of Official Foreign Exchange Reserves (COFER).\n"
        "Data from 1999Q1. CNY is reported separately only from 2016Q4. Shares are of allocated "
        "reserves, i.e. holdings whose currency is reported to the IMF.\n"
        "Values are in USD, so shares also move with exchange rates.",
        "ts_reserves.png", years)


def plot_fx_turnover(data, years=list(range(1989, 2026))):
    plot_share_series(
        data, "Currency shares in global foreign exchange turnover",
        "Share of average daily OTC turnover in April (%), survey years",
        "Source: BIS Triennial Central Bank Survey, OTC foreign exchange turnover.\n"
        "Survey every three years (1989–2025); dots are survey years, lines connect them. "
        "Every trade involves two currencies, so shares sum to 200%.\n"
        "EUR from 2001 (first survey after its introduction), CNY from 1998. Dashed: DEM, the "
        "largest predecessor of the euro. The predecessor currencies are not summed:\n"
        "that would double count trades between them (e.g. DEM/FRF), which disappeared "
        "with the euro.",
        "ts_fx.png", years, marker="o",
        currencies=["USD", "CNY", "EUR", "DEM", "JPY", "CHF"],
        labels={"DEM": "DEM (to 1998)"},
        styles={"DEM": {"color": CURRENCY_COLORS["EUR"], "linestyle": "--",
                        "markerfacecolor": "white"}})


def plot_ir_derivatives(data, years=list(range(1995, 2026))):
    data = data.copy()
    # EUR incl. predecessor currencies (single-currency contracts, so summing is fine).
    # 1995 reports only DEM among them, so the sum would be incomplete: start in 1998.
    legacy = data["EUR_legacy"].where(to_dates(data.index) >= pd.Timestamp(1998, 1, 1))
    data["EUR"] = pd.concat([data["EUR"], legacy], axis=1).sum(axis=1, min_count=1)
    plot_share_series(
        data, "Currency shares in OTC interest rate derivatives turnover",
        "Share of average daily OTC turnover in April (%), survey years",
        "Source: BIS Triennial Central Bank Survey, OTC interest rate derivatives turnover.\n"
        "Survey every three years (1995–2025); dots are survey years, lines connect them. "
        "CHF from 1998, CNY from 2007.\n"
        "EUR from 1998: the 1998 value is the sum of its predecessor currencies (DEM, FRF, ITL, "
        "NLG, ECU, ...); 1995 is omitted because only DEM (11.6%) is reported.\n"
        "The large USD/EUR swings between surveys are in the source data.",
        "ts_ir_derivatives.png", years, marker="o",
        labels={"EUR": "EUR incl.\npredecessors"})


def plot_ir_derivatives_reported(data, years=list(range(1995, 2026))):
    """Same as plot_ir_derivatives, but EUR as reported by the BIS (no predecessor
    currencies added), for comparison with ts_ir_derivatives.png."""
    plot_share_series(
        data, "Currency shares in OTC interest rate derivatives turnover",
        "Share of average daily OTC turnover in April (%), survey years. EUR as reported",
        "Source: BIS Triennial Central Bank Survey, OTC interest rate derivatives turnover.\n"
        "Survey every three years (1995–2025); dots are survey years, lines connect them. "
        "CHF from 1998, CNY from 2007.\n"
        "EUR as reported, from 2001; the euro's predecessor currencies are not included "
        "(their sum was 36.7% in 1998, see ts_ir_derivatives.png).\n"
        "The large USD/EUR swings between surveys are in the source data.",
        "ts_ir_derivatives_reported.png", years, marker="o")


def plot_debt_securities(data, years=list(range(1966, 2026))):
    data = data.copy()
    # Bonds issued before 1999 in the euro's predecessor currencies stay classified
    # under those currencies until they mature, so EUR alone jumps from ~0 and rises
    # partly by reclassification. Main line: EUR + predecessors (continuous);
    # dashed line: EUR as reported, for comparison.
    data["EUR_reported"] = data["EUR"]
    data["EUR"] = data[["EUR", "EUR_legacy"]].sum(axis=1, min_count=1)
    plot_share_series(
        data, "Currency shares in international debt securities",
        "Share of amounts outstanding on international markets (%), quarterly",
        "Source: BIS International Debt Securities statistics, all issuers, by currency of issue.\n"
        "EUR includes the euro's predecessor currencies (DEM, FRF, ITL, ESP, BEF, ATS, FIM, IEP, "
        "PTE, LUF; NLG and ECU not available), which the BIS reclassifies only as bonds mature.\n"
        "Dashed: EUR as reported; the gap is the stock still denominated in predecessor currencies. "
        "Values are in USD, so shares also move with exchange rates.\n"
        "\"International\" includes euro-area issuers borrowing in EUR in another euro-area "
        "market, which overstates the EUR share (cf. the ECB's narrow measure).",
        "ts_debt.png", years,
        currencies=["USD", "CNY", "EUR", "EUR_reported", "JPY", "CHF"],
        labels={"EUR": "EUR incl.\npredecessors", "EUR_reported": "EUR as reported"},
        styles={"EUR_reported": {"color": CURRENCY_COLORS["EUR"], "linestyle": "--",
                                 "linewidth": 1}})


def plot_bank_claims(data, years=list(range(1995, 2026))):
    plot_share_series(
        data, "Currency shares in cross-border bank claims",
        "Share of cross-border claims of BIS reporting banks on all sectors (%), quarterly",
        "Source: BIS Locational Banking Statistics, cross-border claims (loans and deposits).\n"
        "Data from 1995Q4. CNY is not available as a separate currency in the published data. "
        "Values are in USD, so shares also move with exchange rates.",
        "ts_bank_claims.png", years)


plot_reserves(share_data["reserves_share"])
plot_fx_turnover(share_data["fx_share"])
plot_ir_derivatives(share_data["ir_share"])
plot_ir_derivatives_reported(share_data["ir_share"])
plot_debt_securities(share_data["debt_share"])
plot_bank_claims(share_data["deposits_share"])


# --- Trade invoicing by economy ---------------------------------------------------
# China is not in the invoicing data and there is no euro-area aggregate,
# so Germany stands in for the euro area.
ECONOMIES = {"USA": ("United States", "USD"), "DEU": ("Germany", "EUR"),
             "JPN": ("Japan", "JPY"), "GBR": ("United Kingdom", "GBP"),
             "CHE": ("Switzerland", "CHF"), "KOR": ("South Korea", "KRW")}


def plot_invoicing(invoicing, economies, years):
    """One row per economy, Export | Import side by side; one line per invoicing
    currency. "Home" is relabelled with the economy's own currency and skipped
    where it would duplicate USD/EUR (US, euro area)."""
    fig, axes = plt.subplots(len(economies), 2, figsize=(10, 2.2 * len(economies)),
                             sharex=True, sharey=True, squeeze=False)
    for row, (iso, (name, home)) in zip(axes, economies.items()):
        data = invoicing.xs(iso, level="country")
        # add rows for unreported years so lines break there instead of bridging
        data = data.reindex(range(data.index.min(), data.index.max() + 1))
        dates = to_dates(data.index)
        for ax, flow in zip(row, ["Export", "Import"]):
            for col, cur in [("USD", "USD"), ("EUR", "EUR"), ("CNY", "CNY"), ("Home", home)]:
                if col == "Home" and home in ("USD", "EUR", "CNY"):
                    continue
                # markers so isolated years (gaps in reporting) stay visible
                ax.plot(dates, data[(flow, col)], marker="o", markersize=2.5,
                        color=CURRENCY_COLORS[cur],
                        label=f"{cur} (home)" if col == "Home" else cur)
            ax.set_title(f"{name}: {flow.lower()}s", loc="left", fontsize=10)
            ax.grid(True)
        row[0].set_ylabel("Share (%)")
        row[1].legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    axes[0, 0].set_ylim(0, 100)
    for ax in axes[-1]:
        ax.xaxis.set_major_locator(mdates.YearLocator(5))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.xaxis.set_minor_locator(mdates.YearLocator(1))
        ax.set_xlabel("Year")
    axes[-1, 0].set_xlim(pd.Timestamp(years[0], 1, 1), pd.Timestamp(years[-1], 12, 31))
    fig.suptitle("Currency of invoicing in trade, by economy", x=0.02, ha="left",
                 fontsize=13, fontweight="bold")
    fig.text(0.02, -0.01, "Source: Boz et al. (2025). Germany shown for the euro area; "
             "China is not covered.", fontsize=8, color="#52514e")
    plt.tight_layout()
    fig.savefig(Path(__file__).parents[2] / "figures" / "invoicing.png",
                dpi=300, bbox_inches="tight")


plot_invoicing(share_data["invoicing_share"], ECONOMIES, list(range(1992, 2025)))


# --- Share of world trade by economy ----------------------------------------------
# These are *country* shares of world exports/imports (IMF IMTS), not currency
# shares, so they get their own figure. Economies whose currency appears in the
# other figures use that currency's colour (US = USD blue, euro area = EUR green, ...).
TRADE_ECONOMIES = {"USA": ("United States", "C0"), "EA": ("Euro area", "C1"),
                   "CHN": ("China", "C2"), "JPN": ("Japan", "C3"), "CHE": ("Switzerland", "C4"), 
                   "GBR": ("United Kingdom", "C5"), "KOR": ("South Korea", "C6")}


def plot_trade_shares(exports, imports, economies, years):
    """Exports | Imports side by side, one line per economy, as % of world total."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharex=True, sharey=True)
    for ax, (flow, data) in zip(axes, [("exports", exports), ("imports", imports)]):
        dates = to_dates(data.index)
        for iso, (name, color) in economies.items():
            if iso in ["EU", "EA"]:
                data[iso] =  data["EU"] - data["EU_intra"] if iso == "EU" else data["EA"] - data["EA_intra"]
            if iso in data.columns:
                ax.plot(dates, data[iso], color=color, label=name)
        ax.set_title(f"Share of world {flow}", loc="left", fontsize=11)
        ax.grid(True)
        ax.xaxis.set_major_locator(mdates.YearLocator(5))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.xaxis.set_minor_locator(mdates.YearLocator(1))
        ax.set_xlabel("Year")
    axes[0].set_ylabel("% of world total")
    axes[0].set_ylim(bottom=0)
    axes[0].set_xlim(pd.Timestamp(years[0], 1, 1), pd.Timestamp(years[-1], 12, 31))
    axes[1].legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    fig.suptitle("Share of world trade, by economy", x=0.02, ha="left",
                 fontsize=13, fontweight="bold")
    fig.text(0.02, -0.02, "Source: IMF IMTS, quarterly. Exports FOB, imports CIF, in USD. "
             "Euro area = IMF aggregate G163.", fontsize=8, color="#52514e")
    plt.tight_layout()
    fig.savefig(Path(__file__).parents[2] / "figures" / "trade_shares.png",
                dpi=300, bbox_inches="tight")


plot_trade_shares(share_data["exports_share"], share_data["imports_share"],
                  TRADE_ECONOMIES, list(range(1992, 2026)))