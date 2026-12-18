import pandas as pd
import glob
from pathlib import Path
import os

"""Load data from CSV files.
-- This includes both raw data (downloaded from the BIS API) and processed data (tidied and cached for analysis).
-- Optionally the percentage share data can be loaded."""

# Load data
def load_raw_data() -> dict[str, pd.DataFrame]:
    """Load all raw CSV files into a dictionary of DataFrames."""
    Parent = Path(__file__).parent.parent.parent
    filepath = Path(Parent/ "data" / "raw")
    all_files = Path(filepath).glob("*.csv") 
    data: dict[str, pd.DataFrame] = {}
    for f in all_files:
        name = Path(f).stem
        data[name] = pd.read_csv(f)
    msg = f"Loaded {len(data)} raw datasets: {list(data.keys())}"
    print(msg)
    return data


def load_processed_data() -> dict[str, pd.DataFrame]:
    """Load all processed CSV files into a dictionary of DataFrames."""
    Parent = Path(__file__).parent.parent.parent
    filepath = Path(Parent/ "data" / "processed")
    all_files = Path(filepath).glob("*.csv") 
    data: dict[str, pd.DataFrame] = {}
    for f in all_files:
        name = Path(f).stem
        data[name] = pd.read_csv(f)
    msg = f"Loaded {len(data)} processed datasets: {list(data.keys())}"
    print(msg)
    return data


def load_share_data() -> dict[str, pd.DataFrame]:
    """Load all processed CSV files into a dictionary of DataFrames."""
    def shares(df: pd.DataFrame) -> pd.DataFrame:
        """Each currency as % of the "Total" column."""
        df = df.set_index("date")
        df = df.astype(float)
        return df.drop(columns="Total").div(df["Total"], axis=0) * 100
    Parent = Path(__file__).parent.parent.parent
    filepath = Path(Parent/ "data" / "processed")
    li = ['fx', 'ir', 'deposits', 'debt', 'reserves', 'fx_snb', 'exports', 'imports']
    all_files = [os.path.join(filepath, f"{i}.csv") for i in li] 
    data: dict[str, pd.DataFrame] = {}
    for f in all_files:
        name = Path(f).stem
        data[name] = pd.read_csv(f)
    for k in list(data.keys()):
        data[k + "_share"] = shares(data[k])
    msg = f"Loaded {len(data)} processed datasets: {list(data.keys())}"
    r = dict(data)
    for name in li:
        del r[name]
    # two header rows (flow, currency) and two index columns (date, country);
    # already in percent (Boz et al.), so no shares() needed
    r['invoicing_share'] = pd.read_csv(Path(filepath / "invoicing.csv"),
                                       header=[0, 1], index_col=[0, 1])
    msg = f"Loaded {len(r)} processed datasets: {list(r.keys())}"
    print(msg)
    return r

# Save tables for the paper
def save_table(table: pd.DataFrame, name: str, title: str, note: str,
               indented=(), decimals: dict | None = None) -> None:
    """Write table to results/ as .csv, as Word-friendly .html (open in Word or copy from a
    browser; academic style: rules above/below the header and at the bottom).
    Columns whose name starts with "Change" get a sign; NaN = blank; a "\\n" in a column name
    becomes a line break in the html header. Rows in `indented` are indented; `decimals` maps
    row labels to decimal places (default 1)."""
    res_dir = Path(__file__).parent.parent.parent / "results"
    res_dir.mkdir(exist_ok=True)
    decimals = decimals or {}
    table.rename(columns=lambda c: c.replace("\n", " ")).round(2).to_csv(res_dir / f"{name}.csv")
    cell, rule = "padding:2pt 8pt;", "1px solid black;"
    head = "".join(f"<th style='{cell}border-top:{rule}border-bottom:{rule}"
                   f"text-align:{'left' if i == 0 else 'right'};vertical-align:bottom'>{h.replace(chr(10), '<br>')}</th>"
                   for i, h in enumerate([""] + list(table.columns)))
    body = []
    for i, (label, row) in enumerate(table.iterrows()):
        bottom = f"border-bottom:{rule}" if i == len(table) - 1 else ""
        indent = "padding-left:20pt;" if label in indented else ""
        d = decimals.get(label, 1)
        vals = ["" if pd.isna(v) else f"{v:+.{d}f}" if c.startswith("Change") else f"{v:.{d}f}"
                for c, v in row.items()]
        body.append(f"<tr><td style='{cell}{bottom}{indent}'>{label}</td>"
                    + "".join(f"<td style='{cell}{bottom}text-align:right'>{v}</td>" for v in vals) + "</tr>")
    font = "font-family:'Times New Roman',serif;font-size:11pt"
    html = (f"<html><head><meta charset='utf-8'><title>{title}</title></head><body style=\"{font}\">\n"
            f"<p><b>{title}</b></p>\n<table style=\"border-collapse:collapse;{font}\">\n<tr>{head}</tr>\n"
            + "\n".join(body) + f"\n</table>\n<p style='font-size:9pt'>{note}</p>\n</body></html>\n")
    (res_dir / f"{name}.html").write_text(html, encoding="utf-8")
    print(table.round(2).to_string(), "\nsaved", res_dir / f"{name}.html")
