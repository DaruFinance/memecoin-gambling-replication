"""Paths used by every script. Inputs and intermediate tables live under MEMECOIN_PAPER_DATA (default: data/ in the
repository root); the aggregated results behind the paper's tables and figures are written to results/aggregates
(MEMECOIN_PAPER_AGG, _FIGURES and _TABLES override the output folders; the smoke test uses them to keep its output apart)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("MEMECOIN_PAPER_DATA", os.path.join(ROOT, "data"))
TMP = os.environ.get("MEMECOIN_PAPER_TMP", os.path.join(DATA, "tmp"))
AGG = os.environ.get("MEMECOIN_PAPER_AGG", os.path.join(ROOT, "results", "aggregates"))
FIGURES = os.environ.get("MEMECOIN_PAPER_FIGURES", os.path.join(ROOT, "results", "figures"))
TABLES = os.environ.get("MEMECOIN_PAPER_TABLES", os.path.join(ROOT, "results", "tables"))
for _d in (TMP, AGG, FIGURES, TABLES):
    os.makedirs(_d, exist_ok=True)


def venues_from_argv(known):
    """Venues named on the command line, in the order of `known`; all of them when none is named."""
    args = sys.argv[1:]
    if set(args) - set(known):
        sys.exit(f"unknown venue {sorted(set(args) - set(known))}; choose from {list(known)}")
    return [v for v in known if v in args or not args]


def save_part(name, part, order):
    """Write the keys in `part` into AGG/<name>, keeping the other venues' keys already in the file."""
    path = os.path.join(AGG, name)
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(part)
    with open(path + ".tmp", "w") as f:
        json.dump({k: old[k] for k in order if k in old}, f, indent=1, default=float)
    os.replace(path + ".tmp", path)
