---
title: "Dollar Dominance"
author: "Andrin Kai Gisler, Paul Schröder"
date: 2026-11-21
draft: false
---

# Dollar Dominance – Data and Code

Code, figures and tables for the paper on the international role of the US dollar,
the euro and the renminbi.

## Contents

1. [Project layout](#project-layout)
2. [Setup and run order](#setup-and-run-order)
3. [Scripts, outputs and where they are used in the paper and presentation](#scripts-outputs-and-where-they-are-used-in-the-paper-and-presentation)
4. [Data processing](#data-processing)
5. [Method choices](#method-choices)
6. [R1 – How strongly do exchange rates drive the USD reserve share?](#r1--how-strongly-do-exchange-rates-drive-the-usd-reserve-share)
7. [R2 – Trend and trend breaks of the USD share by function](#r2--trend-and-trend-breaks-of-the-usd-share-by-function)
8. [R3 – Trade with China and RMB swap lines](#r3--trade-with-china-and-rmb-swap-lines)
9. [R4 – Political distance and central bank gold](#r4--political-distance-and-central-bank-gold)
10. [R5 – Oil and gas trade outside the USD](#r5--oil-and-gas-trade-outside-the-usd)
11. [R6 – The franc, the dollar and the yen as safe havens](#r6--the-franc-the-dollar-and-the-yen-as-safe-havens)
12. [R6b – Pass-through of the franc to Swiss import prices](#r6b--pass-through-of-the-franc-to-swiss-import-prices)
13. [R7 – Event study: did the dollar recover after April 2025, and was it a crisis?](#r7--event-study-did-the-dollar-recover-after-april-2025-and-was-it-a-crisis)
14. [Data sources](#data-sources)

---

## Project layout

```
Code/
├── src/code/         analysis scripts 01–16, 17_export_overleaf.py, XX_load_data.py (shared loaders)
├── data/raw/         API downloads, cached by 01_download.py      (not in git)
├── data/processed/   tidied data and intermediate results          (not in git)
├── figures/          all figures (PNG, 300 dpi; paper versions also as PDF, slide versions
│                     as PDF only)
├── results/          regression output, tables (.html for Word, .csv), estimates for LaTeX
├── inputs/           local inputs without an API: trade invoicing (ICPD 2.0), SWIFT rankings
│                     (extracted in swift/), Heatmap 2 ratings, BFS import prices (R6b check)
└── swift/            extraction of the SWIFT payment series from archived reports (scripts,
                      link list, method notes; reports and OCR output not in git)
```

The trade invoicing data (Boz et al., 2025; ICPD 2.0) are not available through an API and
are included as a file: `inputs/trade_invoicing.xlsx` (citation: `inputs/trade_invoicing_citation.bib`).

## Setup and run order

The environment is managed with `uv` (Python ≥ 3.14, see `pyproject.toml` / `uv.lock`).
`xlrd` is needed to read the Chinn–Ito `.xls`.

```
uv sync
uv run src/code/01_download.py
```

**Downloads.** `01_download.py` downloads all data (BIS, IMF, FRED, SNB, Japan MoF, IMF WEO,
Chinn–Ito, World Bank, UN voting data, liquidity lines, ATOP, UN Comtrade, Eurostat) into `data/raw/` and writes the tidied versions to `data/processed/`.
To avoid unnecessary API calls, the script stops with `exit(...)` after printing when each
cached file was last modified. **Remove that line to download fresh data.**

**Run order**

```
01_download.py  ->  04_valuation.py  ->  07_reserves_valuation.py, 10_trend.py
                ->  02_heatmap1.py, 03_timeseries.py
                ->  05_heatmap_overview.py, 06_trade_decoupling.py, 08_safe_haven.py, 09_determinants.py,
                    11_rmb_infra.py, 12_gold_sanctions.py, 13_oil_potential.py, 14_chf.py, 15_heatmap2.py,
                    16_event_study.py
                ->  17_export_overleaf.py   (last: copies tables and figures into the paper)
```

- Everything reads from `data/`, so `01_download.py` must have run at least once.
- `07` and `10` need `data/processed/reserves_share_constfx.csv`, which `04` writes.
- `10` also reads the SWIFT series in `inputs/swift_rankings.csv` (built in `swift/`, see `swift/README.md`).
- All other scripts only depend on `01`.

**Figures.** Scripts `04`–`08` and `10`–`15` write two versions of each figure: `*_paper.png`
and `*_paper.pdf` without title and notes (these go into the paper), and `*.png` with sources
and notes in the image (for Word).

**Slide figures.** `05`–`08` also write `*_slides.pdf`: a single panel of the paper figure,
drawn by the same function as the paper panel (so the numbers are identical) but in a
format that fits a 16:9 slide. They are used in the presentation
(`presentation/presentation.tex` in the paper repository, see its README); no figure is
cropped in LaTeX. The PDFs are saved without a creation date, so a re-run only changes them
when the content changes.

| Slide figure | Script | Content | Slide |
|---|---|---|---|
| `heatmap_overview_slides` | `05` | USD block of Figure 1 | 4 |
| `reserves_valuation_slides` | `07` | panel (a) of Figure 2: USD reserve share, actual vs constant exchange rates | 5 |
| `reserves_changes_slides` | `07` | panel (b) of Figure 2: change in reserve shares by currency group, 2001Q4–latest | 6 |
| `trade_decoupling_slides` | `06` | panel (b) of Figure B6: export share vs invoicing share | 7 |
| `safe_haven_slides` | `08` | panel (a) of Figure 3: broad dollar index over the first 30 trading days of three stress episodes | 8 |
| `heatmap_usd_v2` | `05` | presentation V2: USD block of Figure 1 without the OTC IR derivatives row, reserves row framed | V2 |
| `safe_haven_chf_v2` | `08` | presentation V2: `safe_haven_slides` plus the franc against the USD in 2025 (red) | V2 |

The backup slides use the paper figures `r6_rolling_beta_paper` and `r6b_pass_through_paper`
(`14`). Numbers quoted on the slides that are not in a figure are printed by the scripts:
`05` (USD and CNY invoicing 2015–2023 with and without Russia), `06` (Swiss USD invoicing
shares), `08` (day-10 USD and CHF moves per episode; the 10-day changes in the 10-year and 2-year
Treasury yields are in `data/processed/safe_haven_episodes.csv`).
The two SNB numbers on slide 11 (37% of reserves in USD, CHF 53.1 bn exchange-rate losses in
2025) are taken from the SNB annual results of 2 March 2026.

**Paper (LaTeX / Overleaf).** After re-running the analysis, run

```
uv run src/code/17_export_overleaf.py
```

It writes the table bodies (`tables/*.tex`) and copies the paper and slide figures
(`figures/*.pdf`) into the paper repository `dollar_dominance_paper` and lists the files that changed. That
repository is linked to Overleaf through Overleaf's GitHub sync; clone it next to this one
(`../dollar_dominance_paper`) or pass its path to the script. Its README describes the sync
workflow (commit and push there, then *Pull GitHub changes into Overleaf*). Captions, notes
and sources are written in `main.tex` and edited on Overleaf, not in the code.

**Access dates.** `01_download.py` records when each dataset was downloaded in
`data/download_log.csv`. The export turns these dates into `tables/access_dates.tex` (one
command per data source, e.g. `\AccessCOFER`, and `\AccessAll` for the whole range), which
`references.bib` and Appendix A use, so the access dates in the paper always match the data.
Without a log (data downloaded before it existed) the export uses the modification time of
the files in `data/raw/`. Regression tables (B2, B6–B9, B11, B12) share one style: coefficient
with stars, standard error in parentheses; B10 (R5) is a scenario table.

## Scripts, outputs and where they are used in the paper and presentation

| Script | Output | Paper |
|---|---|---|
| `01_download.py` | `data/raw/*.csv`, `data/processed/*.csv` | – |
| `02_heatmap1.py` | `heatmap1.png` | – |
| `03_timeseries.py` | `timeseries.png`, `ts_*.png`, `invoicing.png`, `trade_shares.png` | – |
| `04_valuation.py` | `reserves_constfx{,_paper}`, `r1_scatter{,_paper}`, `results/r1_dxy_regression.txt`, `data/processed/reserves_share_constfx.csv` | Fig. B3, Fig. B4, Table B2 |
| `05_heatmap_overview.py` | `heatmap_overview_paper` (USD/EUR/CNY), `heatmap_overview_full_paper` and `heatmap_overview` (also JPY/CHF), `heatmap_overview_slides` (USD), `heatmap_usd_v2` (presentation V2), `invoicing_russia_paper`, `results/invoicing_contributions.csv` | Fig. 1, Fig. B1, Fig. B2, slide 4 |
| `06_trade_decoupling.py` | `trade_decoupling{,_paper}`, `trade_decoupling_slides` | Fig. B6, slide 7 |
| `07_reserves_valuation.py` | `reserves_valuation{,_paper}`, `reserves_valuation_slides`, `reserves_changes_slides`, `results/reserves_shift_table.{html,csv}`, `results/reserves_cny_table.{html,csv}` | Fig. 2, Table B3, Table B4, slides 5, 6 |
| `08_safe_haven.py` | `safe_haven{,_paper}`, `safe_haven_slides`, `safe_haven_chf_v2` (presentation V2), `safe_haven_beta`, `data/processed/safe_haven_episodes.csv` (incl. 10-year and 2-year Treasury yields) | Fig. 3, Fig. B5, slide 8 |
| `09_determinants.py` | `results/determinants_table.{html,csv}`, `data/processed/determinants.csv` | Table B5 |
| `10_trend.py` | `r2_trend{,_paper}`, `r2_swift{,_paper}`, `results/r2_trend_*`, `results/r2_swift_*` (table, estimates, regression output) | Tables B6, B7, Figs. B7, B8 (R2) |
| `11_rmb_infra.py` | `r3_swap_lines{,_paper}`, `results/r3_rmb_infra_table.{html,csv}`, `results/r3_rmb_infra_estimates.csv`, `results/r3_rmb_infra_regression.txt`, `data/processed/r3_sample.csv` | Table B8, Fig. B9 (R3) |
| `12_gold_sanctions.py` | `r4_gold_scatter{,_paper}`, `results/r4_gold_table.{html,csv}`, `results/r4_estimates.csv`, `results/r4_gold_regression.txt`, `results/r4_sample.csv`, `results/r4_world_gold_share.csv` (gold share of world reserves at market value, Section 6.1) | Table B9, Fig. B10 (R4), Section 6.1 |
| `13_oil_potential.py` | `r5_oil_potential{,_paper}`, `results/r5_oil_potential_table.{html,csv}`, `results/r5_estimates.csv`, `results/r5_world_totals.csv` | Table B10, Fig. B11 (R5) |
| `14_chf.py` | `r6_rolling_beta{,_paper}`, `r6b_pass_through{,_paper}`, `results/r6_*`, `results/r6b_*` (tables, estimates, regression output) | Tables B11, B12, Figs. B12, B13 (R6, R6b), backup slides |
| `15_heatmap2.py` | `heatmap2{,_paper}`, `results/heatmap2_rationale.{html,csv}`; ratings in `inputs/heatmap2_assessment.csv` | Heatmap 2 (vulnerability) |
| `16_event_study.py` | `r7_event_study{,_paper}`, `results/r7_event_study_estimates.csv`, `results/r7_stress.csv`, `results/r7_event_study_table.{html,csv}`, `results/r7_factor_model.txt`, `results/r7_reversal_test.csv` | Table B13, Fig. B14 (R7), Section 5.2 |
| `17_export_overleaf.py` | `../dollar_dominance_paper/tables/*.tex` (table bodies), `.../figures/*.pdf` (paper and slide figures) | all data tables and figures, presentation figures |
| `XX_load_data.py` | helper: loads raw/processed data, computes currency shares, writes Word tables (`save_table`) | – |

Figure names without extension: `*_paper` exists as `.png` and `.pdf`, `*_slides` as `.pdf`
(`heatmap_overview_slides` also as `.png`), the others as `.png`.
Word tables: open the `.html` in Word or copy it from a browser; the `.csv` has the numbers.

`05_heatmap_compact.py` and its PNGs are an earlier version that is no longer used and is
not in git.

---

## Data processing

Target shape for every dataset: rows = period, columns = currency/country, USD millions
(except `fx_snb`: CHF millions). The all-currency total is always in column `Total`.

### BIS Triennial Survey – FX and OTC interest rate derivatives turnover
- **Measure**: FX turnover; OTC interest rate derivatives turnover
- **Period**: daily average in April, survey years only
- **Unit**: USD mn

### BIS Locational Banking Statistics (LBS)
- **Measure**: cross-border claims (loans and deposits) on all sectors
- **Unit**: USD mn

### BIS International Debt Securities (IDS)
- **Measure**: amounts outstanding on international markets, all issuers, by currency of issue
- **Unit**: USD mn
- **Coverage**: from 1962
- **Key**: `ISSUER_RES = ISSUER_NAT = 3P` (all countries), `MARKET = C` (international
  markets), `MEASURE = I` (amounts outstanding)

**Caveats**
- The BIS counts as "international" all securities issued outside the issuer's home market.
  This includes euro-area issuers borrowing in EUR in another euro-area market, which
  overstates the EUR share. The ECB therefore reports a "narrow measure" that excludes
  issuance in the borrower's home currency (ECB, *The international role of the euro*,
  annual report), on which the USD share is considerably higher. Cite both in the paper.
- Amounts are converted to USD, so shares move with exchange rates (e.g. a weaker euro
  lowers the EUR share mechanically; part of the 2008 EUR peak is valuation).
- `WS_NA_SEC_DSS` (total debt securities) has no breakdown by individual currency (only
  all / domestic / foreign currency) and cannot be used for currency shares.

### IMF COFER
- **Measure**: allocated FX reserves by currency
- **Unit**: IMF reports USD; converted to USD mn
- **Keys**: `Total` = total allocated reserves (denominator for currency shares),
  `OTHC` = other currencies

### IMF IMTS
- **Exports (FOB)**: goods exports to the world, USD mn
- **Imports (CIF)**: goods imports from the world, USD mn
- **Key**: `G163` = euro area

### Trade invoicing (Boz et al., 2025)
- **Measure**: export invoicing shares in USD, EUR, renminbi and home currency
- **Unit**: percent

---

## Method choices

### Overview heatmap (`05`)
- Periods are 2001–08, 2008–15 and 2015–latest. Triennial BIS data use the survey years
  2001, 2007, 2016 and 2025.
- Invoicing is chain-linked: each period uses every economy that reports at both ends.
- Economies are weighted by goods exports (IMTS).
- Euro-area members are excluded from invoicing.

### Trade vs invoicing (`06`)
- Invoicing is measured in third countries (the issuer itself is excluded).
- 2023 is used because it is the latest year with broad coverage.
- Euro-area members are excluded from all three averages, not only from EUR. About half of
  their exports stay in the euro area and are invoiced in their own currency, so including
  them understates the dollar's role in international trade. Excluding them, in turn,
  restricts the sample to trade outside the euro area and raises the USD share. The script
  prints both variants; the figure shows the first and quotes the second in the note:

  | 2023, % | Excl. euro area (plotted) | Incl. euro area | Issuer's export share |
  |---|---|---|---|
  | USD | 55.8 (93 economies) | 38.8 (112) | 8.6 |
  | EUR | 16.8 (93) | 16.8 (93) | 12.9 |
  | CNY | 2.1 (94) | 1.6 (113) | 14.6 |

  Euro-area members carry 45% of the export weight in the 2023 sample and invoice 18% in
  USD and 74% in EUR. In the text, describe 55.8% as the USD share in the export invoicing
  of economies outside the US and the euro area, and 38.8% as a lower bound.
- The USD invoicing share is 4.5 (incl. euro area) to 6.5 times (excl.) the US export share.
- Russia explains about all of the USD decline since 2015 and about three quarters of the
  CNY gain. `05` plots this in `invoicing_russia_paper` (Figure B2 of the paper): (a) the
  invoicing currencies of Russia's exports, (b) each economy's contribution to the change,
  i.e. its export weight (mean of 2015 and 2023) times the change in its own invoicing share.
  The contributions of all 61 economies are in `results/invoicing_contributions.csv`.
- China does not report to ICPD 2.0, so the CNY share covers only other economies' exports.
  ICPD reports CNY for Russia's exports from 2022 on; a missing CNY value counts as 0.

### Safe haven (`08`)
- Three episodes. Day 0 is the last close before each one:
  - Lehman: 12 Sep 2008
  - Covid: 21 Feb 2020
  - US tariffs: 2 Apr 2025
- FX paths cover 30 trading days. The USD is the broad dollar index; CHF and JPY are
  against the USD.
- 10y yields are the change after 10 days (UST, JGB, Swiss Confederation; the Bund is in the
  CSV only, as is the 2-year Treasury, `DGS2`).
  - The SNB yield series ends on 31 Jul 2025.
  - In 2020, Bank of Japan yield curve control capped JGB yields.
- Rolling 104-week beta of the USD on ΔVIX:
  - USD only. The CHF beta is distorted by the SNB minimum exchange rate of 2011–15.
  - The beta was already near 0 in 2014–18 and is about 0.03 now. So April 2025 is a
    warning signal, not a break.

| | Lehman 2008 | Covid 2020 | Tariffs 2025 |
|---|---|---|---|
| USD, 30 days | +10.7% | +6.1% | −3.0% |
| CHF vs USD, 30 days | −1.7% | 0.0% | +4.9% (≈ +8% after 10 days) |
| UST 10y, 10 days | +11 bp | −72 bp | +9 bp |

### Determinants (`09`)
- GDP shares are at market exchange rates (IMF WEO `NGDPD`). At PPP the US share is 14.6%,
  which matters if someone checks it on Google.
- Euro area: the WEO aggregate for GDP and debt. Chinn–Ito and WGI rule of law are
  GDP-weighted over the 21 members (incl. Bulgaria).

| | USA | Euro area | China |
|---|---|---|---|
| GDP share % (2001) | 26.0 (31.0) | 15.2 (19.5) | 16.6 (4.0) |
| Export share % (2001) | 8.5 (11.7) | 12.7 (14.9) | 14.7 (4.3) |
| Govt. debt % GDP (2001) | 124 (54) | 87 (68) | 99 (24) |
| Chinn–Ito 2023 | 1.00 | 0.99 | 0.16 |
| WGI rule of law 2025 (2015) | 0.79 (1.40) | 1.19 (1.29) | −0.43 (−0.62) |

---

## R1 – How strongly do exchange rates drive the USD reserve share?

Script: `04_valuation.py`

$$\Delta s_{USD,t} = a + b \cdot \Delta \log DXY_t + u_t$$

- **Data**: quarterly 2000Q1–2026Q2 (N = 106). IMF COFER (USD share of allocated reserves, pp);
  FRED Nominal Broad U.S. Dollar Index, end of quarter (`DTWEXBGS`, before 2006 spliced with the
  discontinued `DTWEXB`). Δlog DXY in percent, so b is in pp per 1% dollar appreciation.
- **Standard errors**: Newey-West (HAC), 4 lags.
- **Output**: `results/r1_dxy_regression.txt`, `figures/r1_scatter.png`.

| Regression | b (pp per 1%) | Newey-West SE | R² |
|---|---|---|---|
| Measured USD share | 0.148 | 0.018 | 0.39 |
| USD share at constant exchange rates | −0.112 | 0.019 | 0.29 |

**For the text**: a 1% appreciation of the dollar raises the measured USD share by about
0.15 pp; 39% of the quarterly fluctuations of the USD share are explained by dollar movements.

### Benchmark for the pure valuation effect: s·(1−s) ≈ 0.23

Split reserves (in USD) into dollar holdings D ≈ 63 (average share since 2000) and everything
else N ≈ 37. If the dollar appreciates by 1% against all other currencies, central banks hold the
same euros and yen, but these are worth 1% fewer dollars: D stays 63, N falls to 36.63.

s = 63 / (63 + 36.63) = 63.23% instead of 63.00%, i.e. **+0.23 pp**.

In general the increase is s·(1−s) per 1% (USD share × non-USD share = 0.63 × 0.37 ≈ 0.23).
This is the **purely mechanical** effect, with no change in what central banks hold.

It is only a rough benchmark because it assumes every other currency moves 1:1 with the dollar
index. In practice the main reserve currencies (EUR, JPY, GBP) move more against the dollar than
the broad index, which also contains many currencies that track the dollar closely. A 1% index
move therefore typically comes with a larger move in the reserve currencies, so the mechanical
effect is somewhat above 0.23. The 0.26 estimated below fits that.

### Why b = 0.148 is smaller than the pure valuation effect

The measured change in the USD share has two parts:

  Δs (measured) = valuation effect + change in actual holdings

The constant-exchange-rate share removes the valuation effect, so its change is just the change
in holdings. Running the same regression on each part gives coefficients that add up:

| Regression | b |
|---|---|
| Measured share (R1) | 0.148 |
| = valuation effect | **+0.260** (= 0.148 − (−0.112)) |
| + change in holdings (constant-exchange-rate share) | **−0.112** |

When the dollar appreciates, the **valuation effect** pushes the USD share up by about 0.26 pp
per 1%. In the same quarters, **actual dollar holdings** shrink compared with other currencies,
by about 0.11 pp per 1%. The measured share shows only the net result, 0.15.

Why holdings fall when the dollar is strong is an interpretation; the data alone don't prove it.
Plausible explanations:
- **FX intervention**: when the dollar strengthens, emerging-market central banks sell dollars
  to support their own currencies (e.g. 2022).
- **Rebalancing**: reserve managers with fixed target weights sell some of the currency that has
  gained value to get back to target.

### What this means for the text

- For "how much does the *measured* USD share change when the dollar rises 1%": **b = 0.148**.
- R² = 0.39 measures how strongly the share moves with the dollar overall, including the central
  banks' reaction. So write "39% of the quarterly fluctuations are explained by dollar
  movements", not that they *are* exchange-rate effects.
- For the pure valuation effect, use the constant-exchange-rate calculation: 0.26 pp per 1%,
  or the 2026Q1 split below.

### 2026Q1: how much of the rise in the USD share was valuation?

USD share +0.66 pp, dollar index +1.07%.

| Method | Valuation part |
|---|---|
| Regression (b × Δlog DXY) | +0.16 pp = 24% |
| Constant-exchange-rate shares (own calculation, `04_valuation.py`) | +0.32 pp = **49%** |

The 49% is our own calculation, not a figure from the IMF. It is consistent with the IMF's
statement that the 2026Q1 rise was about half a valuation effect. The regression gives less
because its b includes the central banks' counter-reaction, and the broad dollar index weights
currencies differently from reserves.

---

## R2 – Trend and trend breaks of the USD share by function

Script: `10_trend.py`. How many pp per year does the dollar lose or gain in each function, and
did the pace change after the financial crisis, after 2015 or after 2022?

$$s_t = a + b\,t + \sum_{k=1}^{3} \left[ c_k D_{k,t} + d_k D_{k,t} (t - T_k) \right] + u_t$$

- **Data**: quarterly 2000Q1–2026Q2 (N = 106). USD share of COFER reserves, BIS international
  debt securities and BIS LBS cross-border bank claims, each **reported** and at **constant
  exchange rates**. t in years, so slopes are in pp per year.
- **Breaks** (fixed by events, not chosen from the data; they match the heatmap periods):
  T₁ = 2009Q1 (financial crisis), T₂ = 2016Q1 (renminbi in the SDR basket), T₃ = 2022Q1
  (sanctions on Russia). Four segments with trends b, b + d₁, b + d₁ + d₂, b + d₁ + d₂ + d₃;
  d_k = change in trend (t-test = test for a break at a known date). Time in the interactions
  is measured from the break, so c_k is the jump in the level at the break itself.
- **Constant exchange rates**: COFER from `04_valuation.py` (variant a). The two BIS series are
  revalued in `10_trend.py` with the same method: EUR, JPY, GBP, CHF and CNY amounts at the
  end-of-quarter exchange rates of the latest quarter (pre-euro legacy currencies with the EUR
  rate), other currencies (4–10% of the total) not revalued.
- **Standard errors**: Newey-West (HAC), 4 lags. Robustness: continuous model without jumps
  (in `results/r2_trend_regression.txt`).
- **Output**: `results/r2_trend_table.{html,csv}`, `results/r2_trend_estimates.csv`,
  `results/r2_trend_regression.txt`, `figures/r2_trend_paper.{png,pdf}`; in the paper Table B6
  and Figure B7.

**Trends at constant exchange rates, pp per year** (p-values of the trend change in brackets):

| | 2000–2008 | 2009–2015 | 2016–2021 | 2022–latest |
|---|---|---|---|---|
| Reserves | +0.00 | −0.25 (0.12) | −0.70 (0.00) | −0.68 (0.84) |
| International debt securities | −1.34 | +1.60 (0.00) | +0.45 (0.00) | −0.07 (0.00) |
| Cross-border bank claims | +0.45 | +0.28 (0.18) | −0.97 (0.00) | +0.05 (0.00) |

**For the text**:
- **Reserves**: flat at constant exchange rates until the financial crisis; the decline starts
  after 2009 and speeds up after 2016 to about −0.7 pp per year. No change after 2022.
- **The reported reserve series** falls by −0.99 pp per year in 2000–2008. That is almost
  entirely valuation (weak dollar 2002–08), consistent with R1.
- **Debt securities**: the U shape (−1.3 pp, then +1.6 pp per year) is not valuation; it remains
  at constant exchange rates. It reflects the boom in euro issuance before 2008 (BIS counts
  euro-area issuers borrowing in EUR in other euro-area markets as international) and its
  stagnation during the financial and euro crises: EUR amounts grew 22% p.a. in 2000–08 and
  about 0% in 2009–15, USD amounts steadily 5–7% p.a.
- **Bank claims**: dollar gains until 2015, −1 pp per year in 2016–2021, flat since 2022.
- **2022**: in none of the three functions does the dollar's decline speed up after 2022. In debt
  securities and bank claims the trend after 2022 is flat (it stops a gain and a loss
  respectively). The period of dollar losses is 2016–2021.

**Caveats**: shares are very persistent, so even HAC p-values are optimistic; read the trends
as descriptive. With four segments, the period after 2022 has only 18 quarters. Payments
(SWIFT) have their own model below because of SWIFT's method change in 2023.


### SWIFT: USD share of global payments (monthly)

Same script, separate model (`results/r2_swift_table.{html,csv}`, `r2_swift_estimates.csv`,
`r2_swift_regression.txt`, `figures/r2_swift{,_paper}`). Data: `inputs/swift_rankings.csv`,
the global ranking by value extracted from the monthly SWIFT RMB Tracker reports (how it was
built: `swift/README.md` and `swift/STATUS.md`; every value lists its reports and pages in the
column `sources`, and `swift/sources.csv` gives the archived link of every report). SWIFT method periods: B Jan 2014–Feb 2023
(MT 103/202), transition Mar–Jun 2023 (excluded), C from Jul 2023 (incl. ISO 20022; USD about
4 pp higher). Breaks in 2016 and 2022 as above, plus a separate level and trend for C;
Newey-West, 12 lags.

| USD share, pp per year | 2014–2015 | 2016–2021 | 2022–Feb 2023 | Jul 2023–latest |
|---|---|---|---|---|
| SWIFT global payments | +2.01 | −0.34 | +1.14 (n.s.) | +1.17 |

In payments, the dollar's share declined slightly in 2016–2021 and has risen since 2022, also
within the new SWIFT method (+1.2 pp per year since Jul 2023); the level shift at the method
change is +4.3 pp. N = 147 months (Jan 2014–Feb 2023 without Nov 2014, and Jul 2023–Sep 2026).
In the paper: Table B7, Figure B8.

---

## R3 – Trade with China and RMB swap lines

Script: `11_rmb_infra.py`. Do countries that trade more with China have RMB infrastructure?

$$\Pr(\text{SwapLine}_i = 1) = \Lambda(a + b_1\,\text{TradeChina}_i + b_2\,\text{TradeUSA}_i + b_3\,\text{Asia}_i + b_4\,\text{GeoDist}_i + b_5 \log \text{GDP}_i)$$

- **Dependent variable**: 1 if the central bank had a PBoC RMB swap line by end-2025 (Bahaj,
  Fuchs & Reis liquidity lines dataset, vintage Jan 2026; 43 recipients). Lines that China
  provides in USD (Chiang Mai Initiative, BRICS reserve arrangement) are not counted.
- **Main specification: without euro-area members.** The euro area has one line, with the
  ECB (Oct 2013). Coding its 20 members as 20 lines would count one decision 20 times and
  shrink the standard errors. Robustness: euro-area members included and coded 1.
- **Regressors, all in 2008** (before 40 of the 43 lines were signed, so not driven by
  trade or politics that followed the lines):
  - TradeChina, TradeUSA: goods exports + imports with China / the US, % of total goods trade
    (IMF IMTS, formerly DOTS)
  - Asia: UN M49 region Asia (incl. Western and Central Asia)
  - GeoDist: |UN General Assembly ideal point − China's| (Bailey, Strezhnev & Voeten 2017)
  - log GDP in USD (IMF WEO)
- **Sample**: 148 countries, 40 with a swap line (robustness incl. euro area: 168 and 60).
  China, Hong Kong and Macao excluded. Every swap-line recipient is in the sample.
- **Models**: logit (average marginal effects, AME) and linear probability model (LPM), both
  with HC1 standard errors. Effects in the table are in pp of probability (× 100); the
  dependent variable itself is 0/1 and the regression output (`.txt`) is unscaled.
- **"+10 pp trade with China"**: two rows. 10 × AME is a linear approximation; "exact" is the
  average change in the predicted probability when every country's trade share with China
  rises by 10 pp (other regressors at actual values). For the LPM both are the same.
- **Output**: `results/r3_rmb_infra_table.{html,csv}`, `results/r3_rmb_infra_estimates.csv`,
  `results/r3_rmb_infra_regression.txt`, `figures/r3_swap_lines_paper.{png,pdf}`,
  `data/processed/r3_sample.csv`; in the paper Table B8 and Figure B9.

**Effects on the probability of a swap line, pp** (p-values in brackets):

| | **Logit, excl. euro area (main)** | LPM, excl. euro area | Logit, incl. euro area | LPM, incl. euro area |
|---|---|---|---|---|
| +10 pp trade with China (exact) | **+9.6 (0.04)** | +9.3 (0.10) | +6.6 (0.21) | +4.8 (0.41) |
| Trade share with the US, per pp | −0.51 (0.06) | −0.29 (0.13) | −0.76 (0.00) | −0.50 (0.01) |
| UN voting distance to China, per unit | +1.6 (0.80) | +5.3 (0.44) | +12.3 (0.06) | +16.3 (0.02) |
| log GDP | +9.4 (0.00) | +9.0 (0.00) | +9.4 (0.00) | +9.6 (0.00) |
| Asia | +7.7 (0.21) | +11.0 (0.20) | +5.3 (0.44) | +6.6 (0.44) |

(p-values of the "+10 pp" row are those of the trade-share coefficient.)

**For the text**:
- **Main result**: +10 pp of trade with China raises the probability of an RMB swap line by
  about 9.6 pp (logit, p = 0.04; LPM p = 0.10). Per standard deviation, trade adds +5.4 pp,
  political distance only +0.9 pp: the trade channel matters, the political one hardly.
- **With the euro area coded 1** (robustness), political distance looks positive and the trade
  effect weaker. That is the euro area: 20 members that are politically far from China and
  trade little with it, but have a line through one decision (PBoC–ECB). In the figure they
  are the hollow circles.
- **Size matters most** (+9 pp per log point of GDP). Countries that trade more with the US
  are less likely to have a line.
- **Interpretation**: China builds its currency infrastructure where its trade is, but use does
  not follow (renminbi share in third-country invoicing about 2%, Fig. B6). For the effect of
  swap lines on renminbi use see Bahaj & Reis (2026).

**Caveats**: only 40 lines outside the euro area, so estimates are imprecise. Measuring the
regressors in 2008 reduces reverse causality but does not rule out other explanations. Japan,
Korea and the Philippines got their lines in 2002–03, before 2008.

---

## R4 – Political distance and central bank gold

Script: `12_gold_sanctions.py`. Did central banks of countries politically further from the US
shift more into gold after the freezing of Russia's reserves in 2022?

$$\Delta \text{GoldShare}_i = a + b_1\,\text{GeoDist}_i + b_2\,\text{Alliance}_i + b_3\,\text{BRICS}_i + b_4\,\text{Reserves/GDP}_i + u_i$$

- **Dependent variable**: change in the gold share of reserves, end-2021 to end-2025, in pp.
  Gold at a **constant price** of USD 1,820 per ounce (median implied market price at end-2021),
  so the share does not rise just because the gold price did:
  gold share = ounces × 1,820 / (reserves excl. gold + ounces × 1,820).
- **Second dependent variable**: net gold purchases = change in ounces × 1,820, in % of reserves
  in 2021. The gold share also moves when FX reserves change (e.g. Lebanon +17 pp without buying
  gold), so purchases measure an active shift into gold more directly.
- **Data**: IMF International Liquidity (`IL`, annual, end of year): gold in fine troy ounces,
  reserves excluding gold, total reserves at market value. Countries without 2025 data (13,
  incl. Russia) use 2024.
- **Regressors, measured in the first year**:
  - GeoDist: |UN General Assembly ideal point − US ideal point| (Bailey, Strezhnev & Voeten 2017)
  - Alliance: defence pact with the US in **ATOP 5.1** (last year 2018): NATO, the Rio Treaty
    (current parties) and bilateral pacts (Japan, Korea, Philippines, Australia, Thailand,
    Pakistan); 51 countries. **The OAS Charter is not counted**: ATOP codes it as a defence pact,
    which would make every OAS member a US ally, including Nicaragua and Venezuela, which left
    the Rio Treaty (exits in ATOP: Mexico 2004, Bolivia and Nicaragua 2014, Venezuela 2015,
    Ecuador 2016; Preble & Lee 2025). **North Macedonia added by hand** (NATO since 27 March
    2020, after ATOP's last year). ATOP's broader "any alliance" also counts consultation and
    non-aggression pacts (incl. Russia and China) and is not used.
  - BRICS: 10 members by 2025 (Brazil, Russia, India, China, South Africa, Egypt, Ethiopia, Iran,
    UAE, Indonesia; Saudi Arabia invited but not confirmed)
  - Reserves in % of GDP (IMF WEO)
- **Sample**: 125 countries (placebo: 133), US excluded. HC1 standard errors.
- **Robustness**: without Russia and China; placebo 2016–2020 (regressors in 2016).
- **Output**: `results/r4_gold_table.{html,csv}`, `results/r4_estimates.csv`,
  `results/r4_gold_regression.txt`, `results/r4_sample.csv` (one row per country),
  `figures/r4_gold_scatter{,_paper}`; in the paper Table B9 and Figure B10.

**Effect of UN voting distance to the US** (p-values in brackets):

| | Coefficient | +1 SD distance |
|---|---|---|
| (1) Change in gold share 2021–2025 | +1.01 (0.21) | +0.7 pp |
| (2) without Russia and China | +1.04 (0.20) | +0.8 pp |
| (3) placebo 2016–2020 | **+1.68 (0.02)** | +1.3 pp |
| (4) net purchases 2021–2025 | +1.06 (0.36) | +0.8 |
| (5) net purchases, placebo 2016–2020 | +0.39 (0.43) | +0.3 |

Defence pact and BRICS are insignificant in all columns.

**For the text**: **a null result.** Political distance does not predict a larger shift into gold
after 2022, and it predicted it at least as well before (placebo). Among the largest buyers
relative to their reserves are NATO members (Poland +6.1 pp, Turkey +5.3 pp, Czech Republic);
China bought 11.5 million ounces but raised its share by only 0.5 pp; Russia +3.6 pp (to 2024).
The sanctions channel acts strongly on the country concerned but is not a systematic shift by
politically distant central banks. On average, central banks bought gold worth 1.3% of their
reserves in 2021–2025.

**Caveats**: small gold-producing countries that buy domestic gold (Kyrgyz Republic +35 pp,
Zimbabwe, Guinea) dominate the variation. ATOP's alliance coding is formal; the Rio Treaty is
largely a "dead letter" (Preble & Lee 2025), and US security partners without a treaty (Gulf
states, Israel, Singapore) count as non-allies.

---

## R5 – Oil and gas trade outside the USD

Script: `13_oil_potential.py`. What share of world oil and gas trade takes place between partners
that could settle outside the dollar? A scenario calculation, no regression.

$$\text{Potential} = \frac{\sum_{e \in E} \sum_{i \in I} X_{e,i}}{\sum X^{\text{World}}}$$

- **Data**: UN Comtrade public API (no key; at most 500 records per call, so `01_download.py`
  spaces and retries the calls). Imports of crude oil (HS 2709) and petroleum gases incl. LNG
  (HS 2711), CIF, USD, **reported by the importer**, because Russia, Iran and Venezuela no longer
  report their exports. World = sum of all reporters' imports; goods trade = all reporters' total
  imports. Main year 2024; 2021 = before the sanctions on Russia; 2025 is not complete yet
  (105 instead of 116 reporters).
- **Scenarios** (growing set of partners):
  - (a) sanctioned exporters (Russia, Iran, Venezuela) → China and India
  - (b) (a) + Gulf states (GCC) → China
  - (c) all BRICS members among each other (10 members as in R4)
- **Relabelled Iranian oil**: China declares Iranian (and Venezuelan) crude as Malaysian after
  ship-to-ship transfers off Malaysia (Reuters, 21 Nov 2025). China's crude imports "from
  Malaysia" minus Malaysia's reported crude exports to China (2024: USD 38 bn) are attributed to
  the sanctioned exporters ("adjusted"). From 2025, part of this oil is declared as Indonesian
  (same article); this matters only if 2025 is used.
- **Output**: `results/r5_oil_potential_table.{html,csv}`, `results/r5_estimates.csv`,
  `results/r5_world_totals.csv`, `figures/r5_oil_potential{,_paper}`; in the paper Table B10 and
  Figure B11.

| Share of world oil and gas trade | 2021 | 2024 | 2024, USD bn | 2024, % of goods trade |
|---|---|---|---|---|
| (a) sanctioned → China, India (reported) | 3.1% | 7.3% | 131 | 0.58% |
| (a') same, adjusted | 3.7% | 9.4% | 169 | 0.75% |
| (b) (a') + Gulf states → China | 11.3% | 16.8% | 301 | 1.33% |
| (c) BRICS among each other (adjusted) | 7.8% | 13.4% | 241 | 1.06% |
| World oil and gas trade | | | 1,793 | 7.9% |

**For the text**: the potential has more than doubled since 2021, mainly through Russian oil to
China (USD 76 bn) and India (USD 53 bn), but even the widest scenario covers only one sixth of
oil and gas trade and 1.3% of world goods trade. Energy can move settlement out of the dollar for
a few large bilateral relationships, not for the bulk of trade.

**Caveats**: Russia, Iran, the UAE and Ethiopia report no imports for 2024, so (c) misses their
(small) oil and gas imports. Oil's share in all dollar payments (asked for in the research
design) has no data source; the share of world goods trade is used instead.

---

## R6 – The franc, the dollar and the yen as safe havens

Script: `14_chf.py`. Does a currency appreciate when market stress rises, and has this changed
since 2025?

$$\Delta \log FX_{j,t} = a_j + b_j\,\Delta VIX_t + c_j\,(\Delta VIX_t \times D_t^{2025+}) + u_{j,t}$$

- **Data**: weekly (Friday close), Jan 2000–Nov 2026 (about 1,400 weeks). USD: Fed nominal broad
  dollar index (`DTWEXBGS`, spliced with `DTWEXB` before 2006, as in R1); CHF, JPY: BIS nominal
  effective exchange rates, broad basket (daily). Δlog in %, + = appreciation; ΔVIX in index
  points. Newey-West SE, 8 lags.
- **Why trade-weighted**: the dollar is itself a safe haven, so against the dollar the franc's
  and the yen's safe-haven effect is partly netted out. Robustness: bilateral CHF and JPY against
  the USD (FRED `DEXSZUS`, `DEXJPUS`, inverted).
- **Output**: `results/r6_safe_haven_table.{html,csv}`, `results/r6_estimates.csv`,
  `results/r6_safe_haven_regression.txt`, `figures/r6_rolling_beta{,_paper}` (rolling 52-week b
  for USD and CHF); in the paper Table B11 and Figure B12.

| % per VIX point | USD (broad) | CHF (NEER) | JPY (NEER) | CHF vs USD | JPY vs USD |
|---|---|---|---|---|---|
| b (until 2024) | +0.079*** | +0.054*** | +0.133*** | +0.017 | +0.101*** |
| c (change since 2025) | −0.045 (p 0.09) | −0.006 | −0.072 (p 0.06) | +0.004 | −0.062 |
| b + c (since 2025) | +0.034 (p 0.15) | +0.048*** | +0.062** | +0.021 | +0.039 |

**For the text**: until 2024, a one-point rise in the VIX appreciated the dollar by 0.08%, the
franc by 0.05% and the yen by 0.13%. Since 2025, the dollar's effect has more than halved and is
no longer significant, while the franc's is unchanged. Against the dollar, the franc shows no
safe-haven effect at all: in stress both appreciate together.

**Caveats**: less than two years since 2025, so c is imprecise (p = 0.09 for the dollar). The
rolling coefficient varies a lot over time (the dollar's was negative in 2017).

---

## R6b – Pass-through of the franc to Swiss import prices

Script: `14_chf.py`. How strongly does an appreciation of the franc lower Swiss import prices?

$$\Delta \log P_t^{\text{Import}} = a + \sum_{k=0}^{4} \beta_k\,\Delta \log NEER_{t-k} + u_t$$

- **Data**: quarterly, 2003Q4–2026Q3 (92 quarters). Swiss import price index (BFS, 2021 = 100,
  monthly from May 2003) via Eurostat (`sts_inpi_m`; the BFS has no API for producer and import
  prices); BIS NEER of the franc. Quarterly averages, complete quarters only. Newey-West SE,
  4 lags.
- **Check against the BFS** (21 Nov 2026, with the BFS file `inputs/su-q-05.04.04.02-ipi-det.xlsx`,
  "Importpreisindex, Detailergebnisse", Dec 2025 = 100): Eurostat C equals BFS C rebased (constant
  ratio 0.973; monthly changes differ by ≤ 0.10 pp from rounding); Eurostat B–D tracks the BFS
  total (quarterly correlation 0.999). R6b on the BFS file: Σβ = −0.827 (total incl. agriculture),
  −0.736 (C), i.e. the same. Agricultural products (section A, 2% of the index; not in the
  Eurostat industry data) alone: Σβ = −0.82 (p = 0.001).
- **Columns**: (1) industrial goods (CPA B–D); (2) + change in the Brent oil price in USD (FRED
  `POILBREUSDM`), because oil is priced in dollars and is a large part of the index;
  (3) manufactured goods (CPA C).
- **Output**: `results/r6b_pass_through_table.{html,csv}`, `results/r6b_estimates.csv`,
  `results/r6b_cumulative_pass_through.csv`, `results/r6b_pass_through_regression.txt`,
  `figures/r6b_pass_through{,_paper}`; in the paper Table B12 and Figure B13.

| | (1) Industry | (2) + oil price | (3) Manufactured goods |
|---|---|---|---|
| Pass-through after one year, Σβ | −0.83*** (0.22) | −0.59*** (0.13) | −0.74*** (0.18) |
| Effect of a 10% appreciation | −8.3% | −5.9% | −7.4% |
| R² | 0.27 | 0.60 | 0.31 |

**For the text**: pass-through is fast and large. More than half occurs within two quarters, and
after one year a 10% appreciation of the franc lowers import prices by about 6–8%. Combined with
R6, a weaker safe-haven role of the dollar means more appreciation pressure on the franc in crises
and more downward pressure on Swiss prices.

---

## R7 – Event study: did the dollar recover after April 2025, and was it a crisis?

Script: `16_event_study.py`. Figure 3 stops after 30 trading days. If the fall of the dollar after
the tariff announcement of 2 April 2025 was a temporary flight out of US assets, it should have
reversed over longer windows, as the dollar gave back its crisis gains after Lehman and Covid-19.

- **Event time**: day 0 = last close before the event (12 Sep 2008, 21 Feb 2020, 2 Apr 2025; the
  tariffs were announced after the US close). Daily returns of the broad dollar index (DTWEXBGS),
  100·Δlog, + = dollar appreciates.
- **Normal return**, estimated over days −530 to −31 (500 trading days, ending 30 days before
  day 0): (1) zero mean (random walk, main); (2) factor model `r = b1·ΔVIX + b2·ΔDGS2`, no constant
  (the dollar's usual response to global risk and to US rate expectations); (3) constant mean
  (robustness only: its drift dominates long windows; in 2025 it lowers the 250-day CAR from
  −4.8% to −7.5%).
  Without a constant, models (1) and (2) do not extrapolate a past trend into long windows.
- **Inference**: Var(CAR) as in MacKinlay (1997) and Campbell, Lo and MacKinlay (1997, eqs. 4.4.9
  and 4.4.12), including parameter uncertainty of the factor
  model. Because a single event has no cross-section and volatility rises in stress, the 2025
  zero-mean CARs also get an empirical p-value: the share of all windows of the same length
  2006–2024 with a larger absolute change.
- **Recovery test**: CAR over days 11–60, 11–90 and 11–250 (> 0 = recovery after the first ten days).
  Full-reversal test (`results/r7_reversal_test.csv`): H0 CAR(11, b) = −CAR(1, 10), i.e. the dollar
  regained its first-ten-day loss by day b. Rejected for b = 60 (p = 0.01), at 10% for b = 90
  (p = 0.09), not for b = 250 (p = 0.31).
- **Crisis test**: VIX peak and days above 30 (250 trading days); St. Louis Fed Financial Stress
  Index (STLFSI4, weekly, 0 = average since 1993): peak and weeks above 0 (52 weeks).

| CAR of the broad dollar index (%) | Lehman 2008 | Covid-19 2020 | Tariffs 2025 | 2025: empirical p |
|---|---|---|---|---|
| Day 1 | +0.3 | +0.3 | −1.3*** | 0.01 |
| Days 1–10 | −0.9 | −0.3 | −2.5*** | 0.03 |
| Days 1–60 | +12.4*** | +5.5*** | −5.5** | 0.06 |
| Days 1–250 | +2.4 | −4.7 | −4.8 | 0.41 |
| Days 11–250 (recovery) | +3.3 | −4.4 | −2.3 | 0.69 |
| Financial stress index, peak | 9.7 | 5.6 | 0.6 | |
| Days with VIX > 30 | 188 | 85 | 14 | |

The factor model gives almost the same CARs (2025: −2.9% over days 1–10, −4.7% over 250 days): the
VIX and the 2-year yield explain little of the fall.

**For the text**: (1) April 2025 was not a financial crisis: the stress index rose above its
average for two weeks only and peaked at 0.6, against 9.7 after Lehman and 5.6 in Covid-19. It was
a short, sharp market shock. (2) The dollar did not recover. The fall on day 1 and over the first
ten days is significant; after day 10 the dollar fell further instead of reversing (−2.3% over
days 11–250), and after 250 days it was still 4.8% below its level on day 0. After Lehman and
Covid-19, by contrast, the dollar's crisis gains reversed within months. Over long windows,
however, the CARs are within the range of normal exchange-rate fluctuations (p = 0.32; empirical
p = 0.41), so a lasting effect can be neither confirmed nor ruled out statistically, and other
news (US monetary and fiscal policy) enters long windows.

---

## Data sources

- Bahaj, Saleem and Ricardo Reis (2026). "Jumpstarting an International Currency," *Review of
  Economic Studies*, 93(6), 3595–3626, doi:10.1093/restud/rdag011.
- Bahaj, Saleem, Marie Fuchs and Ricardo Reis (2026). "The Global Network of Liquidity Lines,"
  *Journal of International Economics*. Dataset (vintage Jan 2026):
  https://r2rsquaredlse.github.io/web-lines/
- Bailey, Michael A., Anton Strezhnev and Erik Voeten (2017). "Estimating Dynamic State
  Preferences from United Nations Voting Data," *Journal of Conflict Resolution*, 61(2),
  430–456. Data: Harvard Dataverse, doi:10.7910/DVN/LEJUQZ.
- Boz, Emine, Anja Brüggen, Camila Casas, Georgios Georgiadis, Gita Gopinath and Arnaud Mehl
  (2025). "Patterns of Invoicing Currency in Global Trade in a Fragmenting World Economy," IMF
  Working Paper 25/178, doi:10.5089/9798229024495.001. Data: ICPD 2.0
  (`inputs/trade_invoicing.xlsx`).
- Chinn, Menzie D. and Hiro Ito (2006). "What Matters for Financial Development? Capital
  Controls, Institutions, and Interactions," *Journal of Development Economics*, 81(1),
  163–192 (October).
- BIS, effective exchange rates (`WS_EER`, nominal, broad basket), daily.
- Eurostat, short-term business statistics, import prices in industry (`sts_inpi_m`), Swiss
  import price index of the Swiss Federal Statistical Office.
- IMF, International Liquidity (`IL`): gold reserves (fine troy ounces), total reserves.
- IMF, International Merchandise Trade Statistics (IMTS), bilateral goods trade.
- IMF via FRED, global price of Brent crude (`POILBREUSDM`).
- Federal Reserve Bank of St. Louis via FRED, St. Louis Fed Financial Stress Index (`STLFSI4`), weekly.
- Campbell, John Y., Andrew W. Lo and A. Craig MacKinlay (1997). *The Econometrics of Financial
  Markets*. Princeton, NJ: Princeton University Press.
- MacKinlay, A. Craig (1997). "Event Studies in Economics and Finance," *Journal of Economic
  Literature*, 35(1), 13–39.
- Leeds, Brett Ashley, Jeffrey M. Ritter, Sara McLaughlin Mitchell and Andrew G. Long (2002).
  "Alliance Treaty Obligations and Provisions, 1815–1944," *International Interactions*, 28(3),
  237–260, doi:10.1080/03050620213653. Data: ATOP version 5.1 (2022), http://www.atopdata.org.
- NATO (2020). "North Macedonia joins NATO as 30th Ally," news release, 27 March 2020.
- Preble, Christopher and Nevada Joan Lee (2025). "The Quiet Demise of the Rio Treaty," Stimson
  Center, 1 August 2025.
- Reuters (2025). "Surging Chinese imports of Indonesia oil point to rebranded Iranian crude,
  traders say," 21 November 2025.
- SWIFT, RMB Tracker and Global Currency Tracker, monthly reports (archived via the Internet
  Archive; extraction in `swift/`).
- UN Comtrade, imports of crude oil (HS 2709) and petroleum gases (HS 2711) by partner, public API.
- UN M49 regions, via https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes.
