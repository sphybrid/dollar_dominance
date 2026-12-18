"""Export all tables and figures of the paper to the local copy of the Overleaf project.

Run after the analysis scripts:
    uv run src/code/17_export_overleaf.py [path/to/overleaf/project]
Default project folder: ../dollar_dominance_paper next to this repository (a clone of the
paper repository that is synced with Overleaf; see its README for the sync workflow). Afterwards, commit and push the changed files in the paper repository and pull them into
Overleaf (Overleaf menu -> GitHub).

What is generated
- tables/*.tex: table BODIES only (tabular). Captions, notes and sources stay in main.tex,
  which loads each body with \\input{tables/<name>}; edit wording there, not here.
- figures/*.pdf: the paper versions of all figures (no titles or notes in the image; vector).
  main.tex uses \\includegraphics{<name>} without extension, and pdfLaTeX prefers the PDF.

Tables (paper numbering)
  Table B3  table2_reserve_shares.tex        results/reserves_shift_table.csv      (07)
  Table B5  table3_determinants.tex          data/processed/determinants.csv       (09)
  Table B2  tableB1_valuation_regression.tex results/r1_dxy_regression.txt         (04)
  Table B4  tableB2_renminbi.tex             results/reserves_cny_table.csv        (07)
  Table B6  tableB3_trend_breaks.tex         results/r2_trend_estimates.csv        (10)
  Table B7  tableB4_swift_trend.tex          results/r2_swift_estimates.csv        (10)
  Table B8  tableB5_swap_lines.tex           results/r3_rmb_infra_estimates.csv    (11)
  Table B9  tableB6_gold_sanctions.tex       results/r4_estimates.csv              (12)
  Table B10 tableB7_oil_potential.tex        results/r5_estimates.csv              (13)
  Table B11 tableB8_safe_haven.tex           results/r6_estimates.csv              (14)
  Table B12 tableB9_pass_through.tex         results/r6b_estimates.csv             (14)
  Table B13 tableB10_event_study.tex         results/r7_event_study_estimates.csv,
                                             results/r7_stress.csv                 (16)
Regression tables (B2, B6-B9, B11-B12) share one style: coefficient with stars, standard error in
parentheses below; *** p < 0.01, ** p < 0.05 (as stated in the table notes in main.tex).
Tables 1 (vulnerability), A1 (data sources), B1 (functions of money) and C1 (scripts) live in
main.tex. The file names keep the numbers of an earlier draft; the list above is current.

tables/access_dates.tex: one command per data source with its download date (from
data/download_log.csv written by 01_download.py), used for the access dates in references.bib
and Appendix A; main.tex loads it in the preamble.
"""
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

CODE = Path(__file__).resolve().parents[2]
OVERLEAF = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    CODE.parent / "dollar_dominance_paper"
RES, PROC, FIG = CODE / "results", CODE / "data" / "processed", CODE / "figures"
if not (OVERLEAF / "main.tex").exists():
    sys.exit(f"Paper repository not found: {OVERLEAF}\n"
             "Clone dollar_dominance_paper next to this repository or pass its path as an argument.")
(OVERLEAF / "tables").mkdir(exist_ok=True)
(OVERLEAF / "figures").mkdir(exist_ok=True)
changed = []


def num(x, d=1, sign=False):
    """Number for a table cell, with a proper minus sign (and a plus sign for changes)."""
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return f"${s}$" if s.startswith(("-", "+")) else s


def stars(p):
    return "" if pd.isna(p) else "^{***}" if p < 0.01 else "^{**}" if p < 0.05 else ""


def coef(b, se, p, d=2):
    """('$-0.99^{***}$', '(0.15)') -- Table B2 style."""
    b = 0.0 if round(b, d) == 0 else b     # no "-0.00"
    return f"${b:.{d}f}{stars(p)}$", f"({se:.{d}f})"


def write_if_changed(path: Path, content: bytes) -> None:
    if not path.exists() or path.read_bytes() != content:
        path.write_bytes(content)
        changed.append(path.relative_to(OVERLEAF))


HEADER = ["% GENERATED FILE -- DO NOT EDIT HERE. Written by src/code/17_export_overleaf.py from the",
          "% analysis output; changes made here are overwritten by the next export. To change the",
          "% numbers or layout, edit the code and re-export. Caption, notes and sources: main.tex."]


def write_table(name, lines):
    write_if_changed(OVERLEAF / "tables" / name, ("\n".join(HEADER + lines) + "\n").encode("utf-8"))


def header(*cols):
    """Bold two-line column headers, e.g. header("(1)", "Reported")."""
    return r"\makecell{\textbf{" + r"}\\\textbf{".join(cols) + "}}"


# ---- Table B3: currency shares of global FX reserves, 2019Q4 vs latest --------------------
t = pd.read_csv(RES / "reserves_shift_table.csv", index_col=0)
c0, c1, ch = t.columns
indent = {"Australian dollar", "Canadian dollar", "Renminbi", "Other currencies"}
body = [r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
        rf" & \textbf{{{c0}}} & \textbf{{{c1}}} & \textbf{{{ch}}} \\", r"\midrule"]
for label, r in t.iterrows():
    lab = (r"\quad " if label in indent else "") + label
    body.append(f"{lab} & {num(r[c0])} & {num(r[c1])} & {num(r[ch], sign=True)} \\\\")
body += [r"\bottomrule", r"\end{tabular}"]
write_table("table2_reserve_shares.tex", body)

# ---- Table B5: determinants, United States vs euro area vs China --------------------------
d = pd.read_csv(PROC / "determinants.csv", index_col=0)
def pair(row, base_row, dec):
    return [f"{num(d.loc[row, c], dec)} ({num(d.loc[base_row, c], dec)})" for c in d.columns]
rows = [
    ("Share of world GDP (\\%, market rates)", pair("GDP share (%)", "GDP share 2001 (%)", 1)),
    ("Share of world goods exports (\\%)", pair("Export share (%)", "Export share 2001 (%)", 1)),
    ("Government debt (\\% of GDP)", pair("Gov. debt (% GDP)", "Gov. debt 2001 (% GDP)", 0)),
    ("Capital account openness (Chinn--Ito)", [num(d.loc["Chinn-Ito (0-1)", c], 2) for c in d.columns]),
    ("Rule of law (WGI)", pair("Rule of law (WGI)", "Rule of law 2015 (WGI)", 2)),
]
body = [r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
        r" & \textbf{United States} & \textbf{Euro area} & \textbf{China} \\", r"\midrule"]
body += [f"{lab} & " + " & ".join(cells) + r" \\" for lab, cells in rows]
body += [r"\bottomrule", r"\end{tabular}"]
write_table("table3_determinants.tex", body)

# ---- Table B2: valuation regression (two OLS outputs in one text file) -------------------
txt = (RES / "r1_dxy_regression.txt").read_text(encoding="utf-8")
models = []
for block in txt.split("OLS Regression Results")[1:]:
    get = lambda var: [float(x) for x in
                       re.search(rf"^{var}\s+(\S+)\s+(\S+)\s+\S+\s+(\S+)", block, re.M).groups()]
    models.append({"const": get("const"), "dxy": get("dlog_dxy"),
                   "r2": float(re.search(r"R-squared:\s+(\S+)", block).group(1)),
                   "n": int(float(re.search(r"No. Observations:\s+(\S+)", block).group(1)))})
(b1, s1), (b2, s2) = coef(*models[0]["dxy"], d=3), coef(*models[1]["dxy"], d=3)
(c1, cs1), (c2, cs2) = coef(*models[0]["const"], d=3), coef(*models[1]["const"], d=3)
body = [r"\begin{tabular}{@{}lcc@{}}", r"\toprule",
        r" & \makecell{\textbf{(1)}\\\textbf{Reported share}} & "
        r"\makecell{\textbf{(2)}\\\textbf{Constant-exchange-}\\\textbf{rate share}} \\", r"\midrule",
        rf"$\Delta$ log broad dollar index (\%) & {b1} & {b2} \\", rf" & {s1} & {s2} \\",
        rf"Constant & {c1} & {c2} \\", rf" & {cs1} & {cs2} \\", r"\addlinespace",
        rf"Observations & {models[0]['n']} & {models[1]['n']} \\",
        rf"$R^2$ & {models[0]['r2']:.2f} & {models[1]['r2']:.2f} \\",
        r"\bottomrule", r"\end{tabular}"]
write_table("tableB1_valuation_regression.tex", body)

# ---- Table B4: renminbi and US dollar shares ----------------------------------------------
t = pd.read_csv(RES / "reserves_cny_table.csv", index_col=0)
def head(col):  # "2016Q4 (first reported)" -> two-line bold header
    m = re.match(r"(.*?)\s*(\(.*\)|\d{4}Q\d \(pp\))$", col)
    if col.startswith("Change since"):
        q = re.search(r"\d{4}Q\d", col).group(0)
        return rf"\makecell{{\textbf{{Change since}}\\\textbf{{{q} (pp)}}}}"
    if m and m.group(1):
        return rf"\makecell{{\textbf{{{m.group(1)}}}\\\textbf{{{m.group(2)}}}}}"
    return rf"\textbf{{{col}}}"
def rowlabel(lab):
    if "constant exchange rates" in lab:
        return r"\makecell[l]{" + lab.replace(" exchange rates", r"\\exchange rates") + "}"
    return lab
body = [r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
        " & " + " & ".join(head(c) for c in t.columns) + r" \\", r"\midrule"]
for label, r in t.iterrows():
    cells = [num(v, 1, sign=c.startswith("Change")) for c, v in r.items()]
    body.append(rowlabel(label) + " & " + " & ".join(cells) + r" \\")
body += [r"\bottomrule", r"\end{tabular}"]
write_table("tableB2_renminbi.tex", body)

# ---- Table B6: trend breaks (R2), Table B2 style ------------------------------------------------
e = pd.read_csv(RES / "r2_trend_estimates.csv")
SERIES = ["Reserves (COFER), reported", "Reserves (COFER), constant exchange rates",
          "International debt securities (BIS), reported",
          "International debt securities (BIS), constant exchange rates",
          "Cross-border bank claims (BIS LBS), reported",
          "Cross-border bank claims (BIS LBS), constant exchange rates"]
assert set(SERIES) == set(e.series), "series names in r2_trend_estimates.csv changed"
get = lambda series, stat: e[(e.series == series) & (e.stat == stat)].iloc[0]
def r2_rows(label, stat):
    cells = [coef(r.estimate, r.se, r.pvalue) for r in (get(s, stat) for s in SERIES)]
    return [f"{label} & " + " & ".join(c[0] for c in cells) + r" \\",
            " & " + " & ".join(c[1] for c in cells) + r" \\"]
trend_stats = [s for s in e.stat.unique() if s.startswith("Trend ")]
break_years = [s.split()[-1] for s in e.stat.unique() if s.startswith("Change in trend ")]
body = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
        r" & \multicolumn{2}{c}{\textbf{Reserves}} & \multicolumn{2}{c}{\textbf{Int.\ debt securities}}"
        r" & \multicolumn{2}{c}{\textbf{Cross-border bank claims}} \\",
        r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
        " & " + " & ".join(header(f"({i})", "Reported" if i % 2 else "Const.\\ FX") for i in range(1, 7)) + r" \\",
        r"\midrule", r"\multicolumn{7}{@{}l}{\textit{Trend (pp per year)}} \\"]
for stat in trend_stats:
    body += r2_rows(r"\quad " + stat.removeprefix("Trend ").replace("–", "--"), stat)
body += [r"\addlinespace", r"\multicolumn{7}{@{}l}{\textit{Change in trend at the break}} \\"]
for yr in break_years:
    body += r2_rows(rf"\quad {yr}Q1", f"Change in trend {yr}")
nobs = [int(get(s, "Observations").estimate) for s in SERIES]
body += [r"\addlinespace", "Observations & " + " & ".join(map(str, nobs)) + r" \\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB3_trend_breaks.tex", body)

# ---- Table B8: trade with China and RMB swap lines (R3), Table B2 style ---------------------------
e = pd.read_csv(RES / "r3_rmb_infra_estimates.csv")
SPECS = [("excl. euro area", "Logit"), ("excl. euro area", "LPM"),
         ("incl. euro area", "Logit"), ("incl. euro area", "LPM")]
val = lambda spec, stat: e[(e["sample"] == spec[0]) & (e.model == spec[1]) & (e.stat == stat)].iloc[0]
VARS = [("trade_china", "Trade share with China (pp)", 2), ("trade_usa", "Trade share with the US (pp)", 2),
        ("asia", "Asia (dummy)", 1), ("geo_dist", "UN voting distance to China", 1),
        ("log_gdp", "log GDP (USD)", 1)]
body = [r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
        r" & \multicolumn{2}{c}{\textbf{Excl.\ euro area (main)}} & \multicolumn{2}{c}{\textbf{Incl.\ euro area}} \\",
        r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
        " & " + " & ".join(header(f"({i})", m) for i, (_, m) in enumerate(SPECS, start=1)) + r" \\",
        r"\midrule"]
for stat, label, dec in VARS:
    cells = [coef(r.estimate, r.se, r.pvalue, dec) for r in (val(s, stat) for s in SPECS)]
    body += [f"{label} & " + " & ".join(c[0] for c in cells) + r" \\",
             " & " + " & ".join(c[1] for c in cells) + r" \\"]
body += [r"\addlinespace",
         "+10 pp trade share with China & " + " & ".join(
             num(val(s, "exact_10pp_trade_china").estimate, 1) for s in SPECS) + r" \\",
         r"\addlinespace",
         "Observations & " + " & ".join(str(int(val(s, "observations").estimate)) for s in SPECS) + r" \\",
         "Countries with a swap line & " + " & ".join(str(int(val(s, "swap_lines").estimate)) for s in SPECS) + r" \\",
         r"Pseudo $R^2$ / $R^2$ & " + " & ".join(f"{val(s, 'r2').estimate:.2f}" for s in SPECS) + r" \\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB5_swap_lines.tex", body)

# ---- Table B7: SWIFT payments, trend of the USD share (R2, monthly), Table B2 style ---------------
e = pd.read_csv(RES / "r2_swift_estimates.csv").set_index("stat")
body = [r"\begin{tabular}{@{}lc@{}}", r"\toprule",
        r" & \makecell{\textbf{USD share of}\\\textbf{global payments}} \\", r"\midrule",
        r"\multicolumn{2}{@{}l}{\textit{Trend (pp per year)}} \\"]
for stat in [s for s in e.index if s.startswith("Trend ")]:
    b, se = coef(e.loc[stat, "estimate"], e.loc[stat, "se"], e.loc[stat, "pvalue"])
    body += [r"\quad " + stat.removeprefix("Trend ").replace("–", "--") + f" & {b} \\\\", f" & {se} \\\\"]
body += [r"\addlinespace", r"\multicolumn{2}{@{}l}{\textit{Change in trend at the break}} \\"]
for stat, label in [("Change in trend 2016", "2016"), ("Change in trend 2022", "2022")]:
    b, se = coef(e.loc[stat, "estimate"], e.loc[stat, "se"], e.loc[stat, "pvalue"])
    body += [rf"\quad {label} & {b} \\", f" & {se} \\\\"]
stat = "Level shift at method change, Jul 2023 (pp)"
b, se = coef(e.loc[stat, "estimate"], e.loc[stat, "se"], e.loc[stat, "pvalue"])
body += [r"\addlinespace", rf"Level shift at SWIFT method change, Jul 2023 (pp) & {b} \\", f" & {se} \\\\",
         r"\addlinespace", f"Observations (months) & {int(e.loc['Observations', 'estimate'])} \\\\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB4_swift_trend.tex", body)

# ---- Table B9: political distance and central bank gold (R4), Table B2 style ---------------------
e = pd.read_csv(RES / "r4_estimates.csv")
SPECS = ["(1) 2021–2025", "(2) without Russia and China", "(3) placebo 2016–2020",
         "(4) purchases 2021–2025", "(5) purchases, placebo 2016–2020"]
assert set(SPECS) == set(e.spec), "specifications in r4_estimates.csv changed"
val = lambda spec, stat: e[(e.spec == spec) & (e.stat == stat)].iloc[0]
HEAD = [("(1)", "2021--25"), ("(2)", "Excl.\\ RUS, CHN"), ("(3)", "2016--20"), ("(4)", "2021--25"), ("(5)", "2016--20")]
body = [r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
        r" & \multicolumn{3}{c}{\textbf{Change in gold share (pp)}} & \multicolumn{2}{c}{\textbf{Net purchases (\% of res.)}} \\",
        r"\cmidrule(lr){2-4}\cmidrule(lr){5-6}",
        " & " + " & ".join(header(*h) for h in HEAD) + r" \\", r"\midrule"]
for stat, label, dec in [("geo_dist", "UN voting distance to the US", 2), ("alliance", "Defence pact with the US", 2),
                         ("brics", "BRICS member", 2), ("res_gdp", "Reserves (\\% of GDP)", 3)]:
    cells = [coef(*val(s, stat)[["estimate", "se", "pvalue"]].astype(float), dec) for s in SPECS]
    body += [f"{label} & " + " & ".join(c[0] for c in cells) + r" \\",
             " & " + " & ".join(c[1] for c in cells) + r" \\"]
body += [r"\addlinespace",
         "+1 SD voting distance & " + " & ".join(
             num(float(val(s, "sd_geo_dist").estimate) * float(val(s, "geo_dist").estimate), 2) for s in SPECS) + r" \\",
         "Mean of dependent variable & " + " & ".join(num(float(val(s, "mean_dep").estimate), 2) for s in SPECS) + r" \\",
         r"\addlinespace",
         "Observations & " + " & ".join(str(int(float(val(s, "observations").estimate))) for s in SPECS) + r" \\",
         r"$R^2$ & " + " & ".join(f"{float(val(s, 'r2').estimate):.2f}" for s in SPECS) + r" \\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB6_gold_sanctions.tex", body)

# ---- Table B10: oil and gas trade that could settle outside the USD (R5, scenarios) -------------
e = pd.read_csv(RES / "r5_estimates.csv")
SCEN = [s for s in dict.fromkeys(e.scenario) if s.startswith("(")]
LAB = {s: s.replace("→", r"$\rightarrow$").replace("(a')", "(a$'$)") for s in SCEN}
get = lambda y, s, c: float(e[(e.year == y) & (e.scenario == s)][c].iloc[0])
body = [r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
        r" & \textbf{2021} & \multicolumn{3}{c}{\textbf{2024}} \\", r"\cmidrule(lr){2-2}\cmidrule(lr){3-5}",
        r" & " + " & ".join([header("\\% of oil", "and gas"), header("\\% of oil", "and gas"), header("USD bn"),
                             header("\\% of goods", "trade")]) + r" \\", r"\midrule"]
for s in SCEN:
    body.append(f"{LAB[s]} & {num(get(2021, s, 'pct_oilgas'))} & {num(get(2024, s, 'pct_oilgas'))} & "
                f"{num(get(2024, s, 'usd_bn'), 0)} & {num(get(2024, s, 'pct_goods'), 2)} \\\\")
w = "World oil and gas trade"
body += [r"\addlinespace",
         f"{w} & {num(get(2021, w, 'pct_oilgas'), 0)} & {num(get(2024, w, 'pct_oilgas'), 0)} & "
         f"{num(get(2024, w, 'usd_bn'), 0)} & {num(get(2024, w, 'pct_goods'), 1)} \\\\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB7_oil_potential.tex", body)

# ---- Table B11: safe-haven regressions (R6), Table B2 style ----------------------------------------
e = pd.read_csv(RES / "r6_estimates.csv")
CUR = ["USD", "CHF", "JPY", "CHF_USD", "JPY_USD"]
assert set(CUR) == set(e.currency), "currencies in r6_estimates.csv changed"
val = lambda cur, stat: e[(e.currency == cur) & (e.stat == stat)].iloc[0]
HEAD = [("(1)", "USD"), ("(2)", "CHF"), ("(3)", "JPY"), ("(4)", "CHF"), ("(5)", "JPY")]
body = [r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
        r" & \multicolumn{3}{c}{\textbf{Trade-weighted (main)}} & \multicolumn{2}{c}{\textbf{Against the USD}} \\",
        r"\cmidrule(lr){2-4}\cmidrule(lr){5-6}",
        " & " + " & ".join(header(*h) for h in HEAD) + r" \\", r"\midrule"]
for stat, label in [("b", r"$\Delta$VIX ($b$)"), ("c", r"$\Delta$VIX $\times$ 2025+ ($c$)"),
                    ("b+c", r"Effect since 2025 ($b+c$)")]:
    cells = [coef(r.estimate, r.se, r.pvalue, 3) for r in (val(c, stat) for c in CUR)]
    if stat == "b+c":
        body.append(r"\addlinespace")
    body += [f"{label} & " + " & ".join(c[0] for c in cells) + r" \\",
             " & " + " & ".join(c[1] for c in cells) + r" \\"]
body += [r"\addlinespace",
         "Observations (weeks) & " + " & ".join(str(int(val(c, "observations").estimate)) for c in CUR) + r" \\",
         r"$R^2$ & " + " & ".join(f"{val(c, 'r2').estimate:.2f}" for c in CUR) + r" \\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB8_safe_haven.tex", body)

# ---- Table B12: exchange-rate pass-through to Swiss import prices (R6b), Table B2 style --------------
e = pd.read_csv(RES / "r6b_estimates.csv")
SPECS = ["(1) Industry total", "(2) + oil price", "(3) Manufactured goods"]
assert set(SPECS) == set(e.spec), "specifications in r6b_estimates.csv changed"
row = lambda spec, stat: e[(e.spec == spec) & (e.stat == stat)]
lags = sorted({s for s in e.stat if s.startswith("dNEER_L")}, key=lambda s: int(s.removeprefix("dNEER_L")))
def b7_rows(label, stat):
    cells = []
    for spec in SPECS:
        r = row(spec, stat)
        cells.append(coef(*r[["estimate", "se", "pvalue"]].astype(float).iloc[0]) if len(r) else ("", ""))
    return [f"{label} & " + " & ".join(c[0] for c in cells) + r" \\",
            " & " + " & ".join(c[1] for c in cells) + r" \\"]
body = [r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
        " & " + " & ".join(header(*spec.split(" ", 1)) for spec in SPECS) + r" \\", r"\midrule",
        r"\multicolumn{4}{@{}l}{\textit{$\Delta$ log NEER of the franc (\%)}} \\"]
for stat in lags:
    k = int(stat.removeprefix("dNEER_L"))
    body += b7_rows(r"\quad Quarter $t$" if k == 0 else rf"\quad Quarter $t-{k}$", stat)
body += [r"\addlinespace"] + b7_rows(r"$\Delta$ log Brent oil price, USD (\%)", "oil")
body += [r"\addlinespace"] + b7_rows(r"Pass-through after one year ($\sum_k \beta_k$)", "sum_beta")
body += [r"\addlinespace",
         "Observations (quarters) & " + " & ".join(str(int(float(row(s, "observations").estimate.iloc[0]))) for s in SPECS) + r" \\",
         r"$R^2$ & " + " & ".join(f"{float(row(s, 'r2').estimate.iloc[0]):.2f}" for s in SPECS) + r" \\",
         r"\bottomrule", r"\end{tabular}"]
write_table("tableB9_pass_through.tex", body)

# ---- Table B13: event study of the broad dollar index (R7) -------------------------------------
# Panel A: CAR with stars and standard error below (Table B2 style); column (5): empirical p-value of the
# 2025 zero-mean CAR (share of all windows of the same length 2006-2024 with a larger absolute move).
# Panel B: stress indicators.
e = pd.read_csv(RES / "r7_event_study_estimates.csv")
COLS = [("Lehman 2008", "zero mean"), ("Covid-19 2020", "zero mean"),
        ("US tariffs 2025", "zero mean"), ("US tariffs 2025", "factor model")]
get = lambda ep, m, a, b: e[(e.episode == ep) & (e.model == m) & (e.start == a) & (e.end == b)].iloc[0]
def window_label(a, b):
    return f"Day {a}" if a == b else f"Days {a} to {b}".replace("-", "$-$")
body = [r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
        r" & \textbf{Lehman} & \textbf{Covid-19} & \multicolumn{3}{c}{\textbf{US tariffs 2025}} \\",
        r"\cmidrule(lr){4-6}",
        " & " + " & ".join([header("(1)", "2008"), header("(2)", "2020"), header("(3)", "Zero mean"),
                            header("(4)", "Factor model"), header("(5)", "Historical", "$p$-value")]) + r" \\",
        r"\midrule", r"\multicolumn{6}{@{}l}{\textit{A. Cumulative abnormal return of the broad dollar index (\%)}} \\"]
WIN = [(-29, 0), (1, 1), (1, 10), (1, 30), (1, 60), (1, 90), (1, 120), (1, 250), (11, 60), (11, 90), (11, 250)]
for a, b in WIN:
    if (a, b) == (11, 60):
        body += [r"\addlinespace", r"\multicolumn{6}{@{}l}{\textit{Recovery after day 10 (+ = recovery)}} \\"]
    cells = [coef(r.car, r.se, r.pvalue) for r in (get(ep, m, a, b) for ep, m in COLS)]
    emp = get("US tariffs 2025", "zero mean", a, b).empirical_p
    lab = (r"\quad " if a > 0 else "") + window_label(a, b)
    body += [f"{lab} & " + " & ".join(c[0] for c in cells) + f" & {emp:.2f} \\\\",
             " & " + " & ".join(c[1] for c in cells) + r" & \\"]
st = pd.read_csv(RES / "r7_stress.csv", index_col=0)
EP = ["Lehman 2008", "Covid-19 2020", "US tariffs 2025"]
body += [r"\addlinespace", r"\multicolumn{6}{@{}l}{\textit{B. Market stress}} \\"]
for row, label, dec in [("VIX on day 0", "VIX on day 0", 0), ("VIX peak (days 1-250)", "VIX, peak (days 1--250)", 0),
                        ("Days with VIX > 30 (days 1-250)", "Days with VIX $>$ 30", 0),
                        ("Financial stress index, peak (52 weeks)", "Stress index, peak (52 weeks)", 1),
                        ("Weeks with financial stress index > 0 (52 weeks)", "Weeks with stress index $>$ 0", 0)]:
    v = [num(st.loc[row, ep], dec) for ep in EP]
    body.append(rf"\quad {label} & {v[0]} & {v[1]} & \multicolumn{{2}}{{c}}{{{v[2]}}} & \\")
body += [r"\bottomrule", r"\end{tabular}"]
write_table("tableB10_event_study.tex", body)

# ---- Access dates of the data sources --------------------------------------------------------
# tables/access_dates.tex defines one LaTeX command per data source with the date the data were
# downloaded (data/download_log.csv written by 01_download.py; for datasets downloaded before the
# log existed, the modification time of data/raw/<dataset>.csv). main.tex loads the file in its
# preamble; references.bib and Appendix A use the commands, e.g. note = {Retrieved \AccessCOFER}.
ACCESS = {                       # command -> datasets in 01_download.py (raw file names)
    "AccessCOFER": ["reserves"],
    "AccessBISIDS": ["debt"],
    "AccessBISLBS": ["deposits"],
    "AccessBISTriennial": ["fx", "ir"],
    "AccessBISXR": ["fx_rates"],
    "AccessIMTS": ["exports", "imports", "exports_intra_EA", "exports_intra_EU", "imports_intra_EA",
                   "imports_intra_EU", "exports_invoicing_weights", "trade_bilateral"],
    "AccessWEO": ["weo_NGDPD", "weo_GGXWDG_NGDP"],
    "AccessChinnIto": ["kaopen"],
    "AccessWGI": ["wgi_rl"],
    "AccessFREDDollar": ["dxy", "dxy_old"],
    "AccessFREDSafeHaven": ["fred_safe_haven"],
    "AccessFREDStress": ["fred_stress"],
    "AccessSNB": ["snb_yields"],
    "AccessMOF": ["jgb_yields"],
    "AccessSwapLines": ["swap_lines"],
    "AccessUNVotes": ["un_ideal_points"],
    "AccessUNMregions": ["regions"],
    "AccessBISEER": ["eer"],
    "AccessImportPrices": ["import_prices_ch"],
    "AccessOil": ["oil"],
    "AccessIMFIL": ["gold_reserves"],
    "AccessATOP": ["atop", "atop_alliances"],
    "AccessComtrade": ["comtrade_world", "comtrade_bilateral", "comtrade_mys"],
}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
log_path = CODE / "data" / "download_log.csv"
log = pd.read_csv(log_path, index_col="dataset")["downloaded"] if log_path.exists() else pd.Series(dtype=str)


def downloaded(dataset: str) -> pd.Timestamp:
    if dataset in log.index:
        return pd.Timestamp(log[dataset]).tz_localize("Europe/Zurich")   # log: local time
    raw = CODE / "data" / "raw" / f"{dataset}.csv"
    if not raw.exists():
        sys.exit(f"No download date for '{dataset}': run 01_download.py first.")
    return pd.Timestamp(raw.stat().st_mtime, unit="s", tz="UTC").tz_convert("Europe/Zurich")


def date_range(dates) -> str:
    """'19 November 2026', '19--20 November 2026' or '30 October -- 2 November 2026'."""
    a, b = min(dates).date(), max(dates).date()
    if a == b:
        return f"{a.day} {MONTHS[a.month - 1]} {a.year}"
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}--{b.day} {MONTHS[a.month - 1]} {a.year}"
    left = f"{a.day} {MONTHS[a.month - 1]}" + ("" if a.year == b.year else f" {a.year}")
    return f"{left} -- {b.day} {MONTHS[b.month - 1]} {b.year}"


dates = {cmd: [downloaded(ds) for ds in sets] for cmd, sets in ACCESS.items()}
lines = ["% GENERATED FILE -- DO NOT EDIT HERE. Written by src/code/17_export_overleaf.py; changes",
         "% made here are overwritten by the next export.",
         "% Access dates of the data sources = download dates in 01_download.py (data/download_log.csv).",
         "% Loaded in the preamble of main.tex; used in references.bib and Appendix A."]
lines += [f"\\newcommand{{\\{cmd}}}{{{date_range(d)}}}" for cmd, d in dates.items()]
lines.append(f"\\newcommand{{\\AccessAll}}{{{date_range([x for d in dates.values() for x in d])}}}")
write_if_changed(OVERLEAF / "tables" / "access_dates.tex", ("\n".join(lines) + "\n").encode("utf-8"))

# ---- Figures: paper versions as PDF -----------------------------------------------------------
FIGURES = ["heatmap_overview_paper",       # Figure 1      (05)
           "reserves_valuation_paper",     # Figure 2      (07)
           "trade_decoupling_paper",       # Figure B6     (06)
           "safe_haven_paper",             # Figure 3      (08)
           "heatmap_overview_full_paper",  # Figure B1     (05)
           "invoicing_russia_paper",       # Figure B2     (05, Russia and export invoicing)
           "reserves_constfx_paper",       # Figure B3     (04)
           "r1_scatter_paper",             # Figure B4     (04)
           "safe_haven_beta",              # Figure B5     (08)
           "r2_trend_paper",               # Figure B7     (10)
           "r2_swift_paper",               # Figure B8     (10, SWIFT)
           "r3_swap_lines_paper",          # Figure B9     (11)
           "r4_gold_scatter_paper",        # Figure B10    (12)
           "r5_oil_potential_paper",       # Figure B11    (13)
           "r6_rolling_beta_paper",        # Figure B12    (14)
           "r6b_pass_through_paper",       # Figure B13    (14)
           "r7_event_study_paper",         # Figure B14    (16)
           "reserves_valuation_slides",    # presentation  (07, panel (a) of Figure 2)
           "heatmap_overview_slides",      # presentation  (05, USD block of Figure 1)
           "safe_haven_slides",            # presentation  (08, panel (a) of Figure 3)
           "reserves_changes_slides",      # presentation  (07, panel (b) of Figure 2)
           "trade_decoupling_slides",      # presentation  (06, panel (b) of Figure B6)
           "heatmap_usd_v2",               # presentation V2 (05, USD block without OTC IR derivatives)
           "safe_haven_chf_v2"]            # presentation V2 (08, dollar paths plus the franc in 2025)
for name in FIGURES:
    write_if_changed(OVERLEAF / "figures" / f"{name}.pdf", (FIG / f"{name}.pdf").read_bytes())

print(f"Paper repository: {OVERLEAF}")
print(f"{len(changed)} file(s) changed -> commit and push in the paper repository, then pull in Overleaf:"
      if changed else "Nothing changed.")
for p in changed:
    print("  ", p)
