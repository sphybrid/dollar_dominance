"""Heatmap 2: vulnerability of the dollar's functions to structural developments.

Rows: the developments of Section 4 (research design, Part 3). Columns: five functions of the
dollar. Each cell is one of four categories, based on three questions: mechanism (why should the
development affect this function?), evidence (do our data - Heatmap 1, R1-R5 - or studies show
changes?), alternative (is there a sufficiently attractive alternative?):
    relevant pressure | limited pressure | unclear evidence | supporting
"Supporting" is needed because existing networks (and partly dollar stablecoins) work against
pressure. The heatmap shows where risks are plausible and documented; it does not yield a
probability of the dollar's decline.

The assessment is a judgement and lives in inputs/heatmap2_assessment.csv (one row per cell:
category plus keywords for mechanism, evidence and alternative = the justification table in the
appendix). Edit ratings there, not here. Initial values: proposal in the research design
(preliminary, to be discussed in the team).

Output: figures/heatmap2.png (with notes), figures/heatmap2_paper.{png,pdf};
        results/heatmap2_rationale.{html,csv} (justification table, Word).
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import XX_load_data as ld

ROOT = Path(__file__).parents[2]
FIG_DIR = ROOT / "figures"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "pdf.fonttype": 42})

STYLE = {   # category -> (face colour, text colour, hatch); red/blue as in Heatmap 1 (colour-blind safe)
    "relevant pressure": ("#d6604d", "white", None),
    "limited pressure": ("#f4c7bb", "#3d3d3a", None),
    "unclear evidence": ("#f2f1ee", "#3d3d3a", "///"),
    "supporting": ("#6fa8dc", "white", None),
}

a = pd.read_csv(ROOT / "inputs" / "heatmap2_assessment.csv", dtype=str, keep_default_na=False)
unknown = set(a["category"]) - set(STYLE)
assert not unknown, f"unknown categories in heatmap2_assessment.csv: {unknown}"
rows = list(dict.fromkeys(a["development"]))
cols = list(dict.fromkeys(a["function"]))
cell = a.set_index(["development", "function"])["category"]


def draw(with_notes: bool, filename: str):
    fig, ax = plt.subplots(figsize=(9, 5.6))
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            cat = cell[(r, c)]
            face, txt, hatch = STYLE[cat]
            ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, facecolor=face, edgecolor="#bdbcb7" if hatch else face,
                                   hatch=hatch, lw=0.6))
            ax.text(j + 0.5, i + 0.5, cat.replace(" ", "\n", 1), ha="center", va="center", fontsize=8, color=txt)
    ax.set_xlim(0, len(cols))
    ax.set_ylim(len(rows), 0)
    ax.set_xticks([j + 0.5 for j in range(len(cols))], [c.replace(" / ", " /\n") for c in cols], fontsize=9)
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(rows))],
                  [r.replace(" and ", " and\n", 1) if len(r) > 28 else r for r in rows], fontsize=9)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    if with_notes:
        fig.text(0.01, -0.01, "Preliminary assessment per cell based on mechanism, evidence (Heatmap 1, R1–R5, "
                 "studies) and alternatives; justification table in the appendix.\nThe heatmap shows where pressure "
                 "is plausible and documented, not a probability of the dollar's decline.",
                 fontsize=7.5, color="#52514e", va="top")
    fig.savefig(FIG_DIR / f"{filename}.png", dpi=300, bbox_inches="tight")
    if not with_notes:
        fig.savefig(FIG_DIR / f"{filename}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)
    print("saved", FIG_DIR / f"{filename}.png")


draw(False, "heatmap2_paper")
draw(True, "heatmap2")

# justification table for the appendix (Word): one row per cell
t = a.set_index(["development", "function"])[["category", "mechanism", "evidence", "alternative"]]
t.to_csv(ROOT / "results" / "heatmap2_rationale.csv")
html = t.reset_index().to_html(index=False, border=0)
(ROOT / "results" / "heatmap2_rationale.html").write_text(
    "<html><head><meta charset='utf-8'><title>Heatmap 2: justification</title></head><body>"
    "<p><b>Heatmap 2: justification per cell (mechanism, evidence, alternative)</b></p>" + html
    + "</body></html>", encoding="utf-8")
n_open = int((a[["mechanism", "evidence", "alternative"]] == "").all(axis=1).sum())
print(f"justification table: results/heatmap2_rationale.html ({n_open} of {len(a)} cells still without keywords)")
