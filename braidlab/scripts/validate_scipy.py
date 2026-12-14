#!/usr/bin/env python3
"""Independent numerical check of JavaScript statistics against SciPy.

Run from any directory: python scripts/validate_scipy.py
Requires Python numpy and scipy, and Node on PATH. No experimental data needed.
"""
from pathlib import Path
import json
import subprocess
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "A": [10, 12, 9, 11, 13],
    "B": [7, 8, 6, 9],
    "C": [14, 13, 15, 16, 14],
    "D": [3.1, 8.5, 2.4, 14.9, 6.3, 1.2, 7.8],
}
source = """
import {summarizeGroups,compareGroups} from './dist/engine.mjs';
const groups = JSON.parse(process.argv[1]);
const rows = Object.entries(groups).flatMap(([group,values])=>values.map((v,i)=>({id:group+i,group,mode:'tensile',metrics:{modulus_GPa:v}})));
console.log(JSON.stringify({groups:summarizeGroups(rows,'modulus_GPa'),pairs:compareGroups(rows,'modulus_GPa')}));
"""
proc = subprocess.run(["node", "--input-type=module", "-e", source, json.dumps(GROUPS)], cwd=ROOT, text=True, capture_output=True, check=True)
actual = json.loads(proc.stdout)
errors = []
checks = 0

def check(label, got, expected, atol=2e-7):
    global checks
    checks += 1
    if got is None or not np.isfinite(got) or not np.isclose(got, expected, rtol=2e-7, atol=atol):
        errors.append({"check": label, "actual": got, "expected": float(expected)})

for summary in actual["groups"]:
    key = summary["group"]
    a = np.array(GROUPS[key], dtype=float)
    se = stats.sem(a)
    half = stats.t.ppf(.975, len(a)-1) * se
    expected = {"mean":a.mean(), "sd":a.std(ddof=1), "se":se, "ciLow":a.mean()-half, "ciHigh":a.mean()+half}
    for field, value in expected.items():
        check(f"{key}.{field}", summary[field], value)

ps = []
for i, pair in enumerate(actual["pairs"]):
    a = np.array(GROUPS[pair["a"]], dtype=float)
    b = np.array(GROUPS[pair["b"]], dtype=float)
    var_a, var_b = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    se = np.sqrt(var_a+var_b)
    df = (var_a+var_b)**2 / (var_a**2/(len(a)-1)+var_b**2/(len(b)-1))
    result = stats.ttest_ind(a,b,equal_var=False)
    difference = a.mean()-b.mean()
    half = stats.t.ppf(.975, df) * se
    for field, value in {"difference":difference,"t":result.statistic,"df":df,"p":result.pvalue,"ciLow":difference-half,"ciHigh":difference+half}.items():
        check(f"{pair['a']}-{pair['b']}.{field}", pair[field], value)
    ps.append((float(result.pvalue), i))

previous = 0
for rank, (p, i) in enumerate(sorted(ps)):
    adjusted = min(1, max(previous, (len(ps)-rank)*p))
    previous = adjusted
    check(f"pair{i}.Holm_p", actual["pairs"][i]["pAdjusted"], adjusted)

print(json.dumps({"reference": "SciPy " + __import__('scipy').__version__, "checks":checks,"passed":checks-len(errors),"failed":len(errors),"errors":errors}, indent=2))
raise SystemExit(1 if errors else 0)
