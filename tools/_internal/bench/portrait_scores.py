"""Public scalar measurements for research-only portrait hair. No media or geometry."""

from .protocol import HUMANOIT, ROOT, render_dependencies, save_csv, targets
from .summary import image_table

METHOD = "humanoit-2d"
PRIVATE = ROOT / "local/humanoit/hair-study/report"
TABLES = ("scores", "summary", "response", "temporal", "readiness")
LABELS = {
    "actor", "method", "cue", "mode", "subset", "split", "glint_left", "glint_right", "residual_pair",
    "residual_probe", "uv_map", "verdict", "failed_gates",
}


def measurements(data):
    """Select labelled scalars from a verified report, never copy a source directory."""
    return {
        table: [
            {
                k: v for k, v in row.items()
                if (k in LABELS and isinstance(v, str)) or v in (None, "") or isinstance(v, (int, float))
            }
            for row in data[table] if row["method"] == METHOD
        ]
        for table in TABLES
    }


def review(folder, data, *, verify=False):
    from .audit import check_table
    from .roster import eligible

    tables = data["numbers"]
    if tables != measurements(tables) or tables["summary"] != list(image_table(tables["scores"])):
        raise ValueError("Portrait results must contain only the approved scalar tables")
    if data["portrait_inputs"] != {a: render_dependencies(a, METHOD) for a in HUMANOIT}:
        raise ValueError("Portrait recipe or neutral drawing has changed")
    cues = targets()[2]
    if len(tables["scores"]) != len(cues) * len(HUMANOIT):
        raise ValueError("Unexpected number of portrait scores")
    for actor in HUMANOIT:
        if [r["cue"] for r in tables["scores"] if r["actor"] == actor] != cues:
            raise ValueError(f"Missing or duplicated portrait cues: {actor}")
    for table in ("response", "temporal", "readiness"):
        if sorted(r["actor"] for r in tables[table]) != sorted(HUMANOIT):
            raise ValueError(f"Incomplete portrait {table}")
    eligible(tables["readiness"])
    for table in TABLES:
        if verify:
            check_table(folder, "portrait/" + table, tables[table])
        else:
            save_csv(folder / "results/portrait" / (table + ".csv"), tables[table])
