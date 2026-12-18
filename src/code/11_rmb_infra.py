"""R3: do countries that trade more with China have RMB infrastructure (cross-section)?

    Pr(SwapLine_i = 1) = Λ(a + b1·TradeChina_i + b2·TradeUSA_i + b3·Asia_i
                             + b4·GeoDist_i + b5·log GDP_i)

  SwapLine_i    1 if country i (its central bank) had a PBoC RMB swap line by the end of
                2025 (Bahaj, Fuchs & Reis, liquidity lines dataset, vintage Jan 2026).
                Main specification: without euro-area members. The euro area has one line,
                with the ECB (Oct 2013); coding its 20 members as 20 lines would count one
                decision 20 times (politically distant from China, little trade with it) and
                shrink the standard errors. Robustness: euro-area members included, coded 1.
  TradeChina_i  goods trade (exports + imports) with China, % of total goods trade (IMF IMTS)
  TradeUSA_i    the same with the United States
  Asia_i        1 for UN M49 region Asia (incl. Western and Central Asia)
  GeoDist_i     |ideal point_i - ideal point_China|, UN General Assembly voting (Bailey,
                Strezhnev & Voeten 2017); larger = politically further from China
  log GDP_i     log nominal GDP in USD (IMF WEO)

All regressors are measured in 2008, before most swap lines were signed (40 of 43 from
2009 on; JPN and KOR 2002, PHL 2003), so they are not driven by trade or politics that
followed the swap lines.
China, Hong Kong and Macao are excluded (part of China; HKG and MAC have lines with the PBoC).

Estimated as logit (average marginal effects) and linear probability model (LPM), both
with heteroskedasticity-robust (HC1) standard errors.
Numbers for the text: effect of +10 pp trade share with China on the probability of a
swap line, and a comparison of the trade and the political channel per standard deviation.

Reads data/processed/trade_bilateral.csv, swap_lines.csv; data/raw/un_ideal_points.csv,
weo_NGDPD.csv, regions.csv (all from 01_download.py).
Output: results/r3_rmb_infra_table.{html,csv} (Word), results/r3_rmb_infra_regression.txt,
        results/r3_rmb_infra_estimates.csv (estimates with standard errors, for the LaTeX table),
        data/processed/r3_sample.csv, figures/r3_swap_lines.png (with notes), r3_swap_lines_paper.{png,pdf}.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
FIG_DIR, RES_DIR = ROOT / "figures", ROOT / "results"
YEAR = 2008
EURO_AREA_2025 = ["AUT", "BEL", "CYP", "DEU", "ESP", "EST", "FIN", "FRA", "GRC", "HRV", "IRL",
                  "ITA", "LTU", "LUX", "LVA", "MLT", "NLD", "PRT", "SVK", "SVN"]   # members end-2025
EXCLUDE = ["CHN", "HKG", "MAC"]
X_VARS = ["trade_china", "trade_usa", "asia", "geo_dist", "log_gdp"]
LABELS = {"trade_china": "Trade share with China (pp)", "trade_usa": "Trade share with the US (pp)",
          "asia": "Asia (dummy)", "geo_dist": "UN voting distance to China",
          "log_gdp": "log GDP (USD)"}
NOTE_COLOR = "#52514e"

# --- data ------------------------------------------------------------------------------
trade = pd.read_csv(PROC / "trade_bilateral.csv", index_col=[0, 1]).xs(YEAR, level="year")
ideal = pd.read_csv(RAW / "un_ideal_points.csv", index_col=0)
ideal = ideal[ideal["year"] == YEAR].set_index("iso3c")["IdealPointFP"]
gdp = pd.read_csv(RAW / "weo_NGDPD.csv", index_col=0)[str(YEAR)]          # USD bn
regions = pd.read_csv(RAW / "regions.csv", index_col=0).set_index("alpha-3")
swaps = pd.read_csv(PROC / "swap_lines.csv", index_col=0, parse_dates=["first_swap_line"])

df = pd.DataFrame({
    "trade_china": trade["share_china"],
    "trade_usa": trade["share_usa"],
    "geo_dist": (ideal - ideal["CHN"]).abs(),
    "log_gdp": np.log(gdp.astype(float)),
    "asia": (regions["region"] == "Asia").astype(float),
    "region": regions["sub-region"],
})
df = df.loc[df.index.str.fullmatch(r"[A-Z]{3}")]                         # ISO countries only
df["swap_line"] = df.index.isin(swaps.index).astype(float)
df.loc[df.index.isin(EURO_AREA_2025), "swap_line"] = 1.0                 # via the ECB line
df["first_swap_line"] = swaps["first_swap_line"].reindex(df.index)
df.loc[df.index.isin(EURO_AREA_2025), "first_swap_line"] = swaps.loc["EA", "first_swap_line"]
df["euro_area"] = df.index.isin(EURO_AREA_2025)
df = df.drop(index=EXCLUDE, errors="ignore").dropna(subset=X_VARS)
df.to_csv(PROC / "r3_sample.csv")

lost = sorted(set(swaps.index) - set(df.index) - set(EXCLUDE) - {"EA"})
print(f"R3 sample: {len(df)} countries, {int(df.swap_line.sum())} with an RMB swap line "
      f"({int(df.euro_area.sum())} of them euro-area members); recipients not in the sample: {lost}")
print(df[X_VARS].describe().round(2).T[["mean", "std", "min", "max"]])


# --- models ----------------------------------------------------------------------------
def fit(data: pd.DataFrame):
    y, X = data["swap_line"], sm.add_constant(data[X_VARS])
    logit = sm.Logit(y, X).fit(disp=False, cov_type="HC1")
    lpm = sm.OLS(y, X).fit(cov_type="HC1")
    ame = logit.get_margeff(at="overall")
    return logit, ame, lpm


# main specification first; column labels in the table
samples = {"Without euro area (main)": df[~df.euro_area],
           "Incl. euro area, coded 1 (robustness)": df}
COL_LABEL = {"Without euro area (main)": "excl. euro area",
             "Incl. euro area, coded 1 (robustness)": "incl. euro area"}
MAIN = "Without euro area (main)"
results, text = {}, []
for name, data in samples.items():
    logit, ame, lpm = fit(data)
    results[name] = (logit, ame, lpm, data)
    text.append(f"=== {name} (N = {len(data)}, swap lines = {int(data.swap_line.sum())})\n\n"
                f"Logit (HC1)\n{logit.summary().as_text()}\n\nAverage marginal effects\n"
                f"{ame.summary().as_text()}\n\nLinear probability model (HC1)\n{lpm.summary().as_text()}\n")
RES_DIR.mkdir(exist_ok=True)
(RES_DIR / "r3_rmb_infra_regression.txt").write_text("\n\n".join(text))

def exact_effect(model, data: pd.DataFrame, var: str = "trade_china", dx: float = 10) -> float:
    """Average change in the predicted probability (pp) when `var` rises by `dx` for every
    country, all other regressors at their actual values. For the logit this is the exact
    discrete effect (10 x AME is only a linear approximation); for the LPM it equals dx x b."""
    X0 = sm.add_constant(data[X_VARS])
    X1 = X0.copy()
    X1[var] += dx
    return float((model.predict(X1) - model.predict(X0)).mean() * 100)


# --- Word table: marginal effects in pp of probability -----------------------------------
cols, estimates = {}, []
for name, (logit, ame, lpm, data) in results.items():
    sd = data[X_VARS].std()                           # SD in the estimation sample
    me = pd.Series(ame.margeff, index=X_VARS) * 100
    me_p = pd.Series(ame.pvalues, index=X_VARS)
    me_se = pd.Series(ame.margeff_se, index=X_VARS) * 100
    for label, model, eff, p, se, extra in [
            ("Logit (AME)", logit, me, me_p, me_se, {"Pseudo R²": logit.prsquared}),
            ("LPM", lpm, lpm.params[X_VARS] * 100, lpm.pvalues[X_VARS], lpm.bse[X_VARS] * 100,
             {"R²": lpm.rsquared})]:
        # long table with standard errors, for the LaTeX table body written by 17_export_overleaf.py
        spec = dict(sample=COL_LABEL[name], model=label.split(" ")[0])
        for v in X_VARS:
            estimates.append(dict(spec, stat=v, estimate=eff[v], se=se[v], pvalue=p[v]))
        for stat, val in [("exact_10pp_trade_china", exact_effect(model, data)),
                          ("observations", len(data)), ("swap_lines", int(data.swap_line.sum())),
                          ("r2", next(iter(extra.values())))]:
            estimates.append(dict(spec, stat=stat, estimate=val, se=None, pvalue=None))
        col = {}
        for v in X_VARS:
            col[LABELS[v]] = eff[v]
            col[f"p-value, {LABELS[v]}"] = p[v]
        col["+10 pp trade with China (10 × ME)"] = 10 * eff["trade_china"]
        col["+10 pp trade with China (exact)"] = exact_effect(model, data)
        col["+1 SD trade share with China"] = sd["trade_china"] * eff["trade_china"]
        col["+1 SD UN voting distance to China"] = sd["geo_dist"] * eff["geo_dist"]
        col["Observations"] = len(data)
        col["Countries with a swap line"] = int(data.swap_line.sum())
        col.update({"Pseudo R² / R²": next(iter(extra.values()))})
        cols[f"{label}\n{COL_LABEL[name]}"] = col
pd.DataFrame(estimates).to_csv(RES_DIR / "r3_rmb_infra_estimates.csv", index=False)
table = pd.DataFrame(cols)
p_rows = [r for r in table.index if r.startswith("p-value")]
ld.save_table(
    table, "r3_rmb_infra_table",
    title="Table R3: Trade with China, politics and PBoC RMB swap lines (effects in pp of probability)",
    note=(f"Own calculations. Cross-section of countries; dependent variable = 1 if the central bank had "
          f"an RMB swap line with the PBoC by end-2025. Main specification (first two columns): without "
          f"euro-area members, whose single line with the ECB would otherwise count as 20 lines; "
          f"robustness (last two columns): euro-area members included and coded 1 through the PBoC–ECB "
          f"line. Regressors in {YEAR}: goods trade (exports + imports) with China and with the US in % of "
          "total goods trade; Asia = UN M49 region Asia; UN voting distance = absolute difference to "
          "China's ideal point in the UN General Assembly; log GDP in USD. Logit: average marginal effects "
          "(ME); LPM: coefficients × 100. +10 pp trade with China: 10 × ME (linear approximation) and "
          "exact = average difference in predicted probability when every country's trade share with "
          "China rises by 10 pp. p-values from heteroskedasticity-robust (HC1) standard errors. China, "
          "Hong Kong and Macao excluded. 1 SD = standard deviation in the estimation sample. "
          "Sources: Bahaj, Fuchs and Reis (2026), liquidity lines dataset (vintage January 2026); "
          "IMF IMTS and World Economic Outlook; Bailey, Strezhnev and Voeten (2017); UN M49 regions."),
    indented=p_rows,
    decimals={**{r: 3 for r in p_rows}, "Observations": 0, "Countries with a swap line": 0,
              "Pseudo R² / R²": 2, LABELS["trade_china"]: 2, LABELS["trade_usa"]: 2},
)

logit, ame, lpm, data = results[MAIN]
me, sd = pd.Series(ame.margeff, index=X_VARS) * 100, data[X_VARS].std()
print(f"\nNumber for the text (logit, main specification without euro area): +10 pp trade share with China -> "
      f"{exact_effect(logit, data):+.1f} pp probability of an RMB swap line (exact; 10 x AME "
      f"{10 * me['trade_china']:+.1f} pp; LPM {1000 * lpm.params['trade_china']:+.1f} pp)")
print(f"Per 1 SD: trade with China {sd['trade_china']:.1f} pp -> {sd['trade_china'] * me['trade_china']:+.1f} pp; "
      f"UN voting distance {sd['geo_dist']:.2f} -> {sd['geo_dist'] * me['geo_dist']:+.1f} pp")

# --- figure: trade with China vs political distance, swap-line countries highlighted ------
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9,
                     "pdf.fonttype": 42})            # TrueType fonts in the PDF (not Type 3)
fig, ax = plt.subplots(figsize=(8, 5.5))
yes = df[(df.swap_line == 1) & ~df.euro_area]
ea, no = df[df.euro_area], df[df.swap_line == 0]
size = lambda d: 8 + 6 * (d["log_gdp"] - df["log_gdp"].min())
ax.scatter(no["trade_china"], no["geo_dist"], s=size(no), color="#b4b2a9", alpha=0.7,
           edgecolor="none", label="No RMB swap line")
ax.scatter(yes["trade_china"], yes["geo_dist"], s=size(yes), color="#ff7f0e", alpha=0.85,
           edgecolor="white", linewidth=0.5, label="RMB swap line with the PBoC")
# euro-area members: not in the main specification (one line with the ECB)
ax.scatter(ea["trade_china"], ea["geo_dist"], s=size(ea), facecolor="none", edgecolor="#ff7f0e",
           linewidth=0.9, label="Euro area (via PBoC–ECB line)")
for iso in ["RUS", "KOR", "AUS", "BRA", "ARG", "GBR", "CHE", "JPN", "MNG", "PAK", "SAU", "USA", "IND",
            "VNM", "DEU", "TUR", "ZAF", "KAZ"]:
    if iso in df.index:
        ax.annotate(iso, (df.loc[iso, "trade_china"], df.loc[iso, "geo_dist"]), fontsize=7,
                    color=NOTE_COLOR, xytext=(3, 2), textcoords="offset points")
ax.set_xlabel(f"Goods trade with China, % of total trade ({YEAR})")
ax.set_ylabel(f"UN voting distance to China ({YEAR})")
ax.set_xscale("log")
ax.set_xticks([0.3, 1, 3, 10, 30], ["0.3", "1", "3", "10", "30"])
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(color="#e4e3df", lw=0.8)
ax.tick_params(length=0)
ax.legend(frameon=False, loc="upper right", fontsize=8)
fig.tight_layout()
fig.savefig(FIG_DIR / "r3_swap_lines_paper.png", dpi=300, bbox_inches="tight")
fig.savefig(FIG_DIR / "r3_swap_lines_paper.pdf", bbox_inches="tight",
            metadata={"CreationDate": None})   # vector, for LaTeX
fig.text(0.01, -0.02,
         f"One dot per country, size by log GDP. Swap line = PBoC RMB swap line by end-2025 (Bahaj, Fuchs & "
         f"Reis 2026); euro-area members (hollow) via the PBoC–ECB line, not in the main specification. "
         f"Trade: IMF IMTS.\nUN voting distance: absolute "
         f"difference to China's UN General Assembly ideal point (Bailey, Strezhnev & Voeten 2017). "
         f"China, Hong Kong and Macao excluded.",
         fontsize=7.5, color=NOTE_COLOR, va="top")
fig.savefig(FIG_DIR / "r3_swap_lines.png", dpi=300, bbox_inches="tight")
print("saved", FIG_DIR / "r3_swap_lines.png")
