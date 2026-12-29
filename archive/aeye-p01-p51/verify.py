"""Offline archive check. No private data, model inference or network calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def check(value, name):
    if not value:
        raise ValueError(name)


def integrity():
    entries = (ROOT / "SHA256SUMS").read_text("utf-8").splitlines()
    names = set()
    for line in entries:
        digest, name = line.split("  ", 1)
        path = ROOT / name
        check(name not in names and path.resolve().is_relative_to(ROOT), name)
        check(not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == digest, name)
        names.add(name)
    for md in ROOT.glob("*.md"):
        for link in re.findall(r"\]\(([^)]+)\)", md.read_text("utf-8")):
            if not link.startswith("https://"):
                check((ROOT / link.split("#")[0]).is_file(), link)
    ids = re.findall(r"^\|(P\d\d)\|", (ROOT / "PILOTS.md").read_text("utf-8"), re.M)
    check(ids == [f"P{i:02}" for i in range(1, 52)], "pilot index")
    records = (ROOT / "provenance.tsv").read_text("utf-8").splitlines()[1:]
    check(len(records) == len({r.split("\t")[0] for r in records}) == 116, "records")
    check(all(re.fullmatch(r"[^\t]+\t[0-9a-f]{64}", r) for r in records), "digests")
    print(f"{len(names)} file checksums, 51 pilot entries, {len(records)} record IDs OK")


def arithmetic():
    data = json.loads((ROOT / "results.json").read_text("utf-8"))
    for phase, left, right, unit, a, b, n, delta in data["paired"]:
        check(0 <= a <= n and 0 <= b <= n and n > 0, phase)
        check(round(100 * (b - a) / n, 2) == delta, phase)
        print(f"{phase} {unit}: {left} {a}/{n} -> {right} {b}/{n} ({delta:+.2f} pp)")
    p = data["P34"]
    u, v = p["two_pair_inputs"], p["three_pair_inputs"]
    check(2*u + 3*v == 100 and u + 2*v == p["minimum_missed_rows"], "P34")
    hard, single, multi = data["paired"][4:7]
    check(all(hard[i] == single[i] + multi[i] for i in (4, 5, 6)), "P34 hard")
    check(sum(data["P38"]["mb_OWR"]) == 8, "P38")
    p = data["P45d"]
    check(p["automatic_rule"] + p["rule_errors"] == p["n"] == p["oracle_supplied_links"], "P45d")
    p = data["P46c"]
    for x, y in (("direct", "cross"), ("clauses", "lists")):
        check([sum(z) for z in zip(p[x], p[y])] == p["dev"] == p["reference_spans"], "P46c")
    check(p["dev"][0] < p["required"] and p["decision"] == "NO-GO", "P46c decision")
    p = data["P50"]
    check(sum(p[k] for k in ("model_calls", "logical", "unsupported", "not_run")) == p["scopes"] == 13, "P50")
    check(p["whole"] == [0, 3] and p["whole"][1] + p["unresolved_clause_calls"] == p["model_calls"] == 5, "P50 calls")
    for key in ("P47b", "P49", "P51"):
        check(data[key]["score"] is None and data[key]["model_calls"] == 0, key)
    check(data["P51"]["decision"] == "HOLD", "P51 decision")
    print("Recorded P50 whole 0/3, 5 NLI calls. P51 HOLD, 0 calls, no score.")


def contracts():
    for seed in ("1", "777"):
        for suite, count in (("p29", 18), ("p36b", 39), ("p37b", 25)):
            run = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "discover"],
                cwd=ROOT / "replay" / suite, env=dict(os.environ, PYTHONHASHSEED=seed),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            )
            check(run.returncode == 0 and f"Ran {count} tests " in run.stdout
                  and run.stdout.rstrip().endswith("OK"), run.stdout)
            print(f"{suite} seed={seed}: {count}/{count} OK")


if __name__ == "__main__":
    integrity()
    arithmetic()
    contracts()
