#!/usr/bin/env python3
"""Compare every run with the run of the same build and number of MPI ranks without EPS_FILTER_MATRIX.
Reads outputs/current and outputs/patched, writes table_all_cases.md. Deviation: largest difference of all printed elements of the
tensors (lines "APT |", "AAT |", "NVP |", "MFP |" with three numbers), in atomic units."""
import os, re
from make_inputs import FILTERS, cases

NUMBER = r"[-+]?\d+\.\d+(?:[EeDd][-+]?\d+)?"


def read(build, project):
    path = f"outputs/{build}/{project}"
    if not os.path.exists(path + ".out"):
        return None, "not run"
    text = open(path + ".out", errors="replace").read()
    if "PROGRAM ENDED AT" not in text:
        place = re.search(r"\* */ \\ +(\S+:\d+) \*", text + open(path + ".stdout", errors="replace").read())
        return None, "stops in " + (place[1] if place else "unknown place")
    rows = re.findall(rf"^ *(?:APT|AAT|NVP|MFP) \| +({NUMBER}) +({NUMBER}) +({NUMBER}) *$", text, re.M)
    return [float(x) for row in rows for x in row], "finishes"


rows, count = [], {b: {"runs": 0, "stops": 0, "largest": 0.0} for b in ("current", "patched")}
for name in cases:
    for ranks in (1, 2, 4):
        for tag in FILTERS:
            cells = []
            for build in ("current", "patched"):
                values, state = read(build, f"{name}_filter_{tag}_n{ranks}")
                if tag != "unset":
                    count[build]["runs"] += 1
                    if values is None:
                        count[build]["stops"] += 1
                    else:
                        reference, _ = read(build, f"{name}_filter_unset_n{ranks}")
                        if reference is None or len(reference) != len(values) or not values:
                            state = "no reference or other number of printed lines"
                        else:
                            deviation = max(abs(a - b) for a, b in zip(values, reference))
                            count[build]["largest"] = max(count[build]["largest"], deviation)
                            state = f"{deviation:.6f} ({len(values)} numbers)"
                elif values is not None:
                    state = f"reference, {len(values)} numbers"
                cells.append(state)
            rows.append(f"| {name} | {ranks} | {tag} | {cells[0]} | {cells[1]} |")
with open("table_all_cases.md", "w") as out:
    out.write("Largest difference of all printed tensor elements to the run without EPS_FILTER_MATRIX (atomic units)\n\n")
    out.write("| system and property | MPI ranks | EPS_FILTER_MATRIX | current CP2K master | this pull request |\n|---|---|---|---|---|\n")
    out.write("\n".join(rows) + "\n")
for build, c in count.items():
    print(f"{build}: {c['stops']} of {c['runs']} runs with the filter do not finish, largest deviation {c['largest']:.6f}")
pairs = [[read(build, f"{name}_filter_unset_n{ranks}")[0] for build in count] for name in cases for ranks in (1, 2, 4)]
compared = [max(abs(a - b) for a, b in zip(*pair)) for pair in pairs if None not in pair]
print(f"without the filter: {len(compared)} of {len(pairs)} runs compared between the builds, largest difference {max(compared):.6f}")
