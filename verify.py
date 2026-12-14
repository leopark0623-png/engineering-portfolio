"""Run the portfolio checks without modifying the reference design outputs."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(directory, *command):
    print(f"\n[{directory.name}] {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=directory, check=True,
                   env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"})


def check_parts(amp):
    with (amp / 'BOM.csv').open(encoding='utf-8', newline='') as source:
        refs = [row['Reference'] + ' ' + row['Value'] for row in csv.DictReader(source)]
    with (ROOT / 'circuitledger/examples/revb.csv').open(encoding='utf-8', newline='') as source:
        costs = [row['name'] for row in csv.DictReader(source)]
    if sorted(refs) != sorted(costs) or len(set(refs)) != 157:
        raise ValueError('CircuitLedger and RevB references differ')
    print('All 157 RevB parts are mapped into CircuitLedger.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kicad', action='store_true', help='regenerate XML and run ERC with KiCad CLI 10')
    args = parser.parse_args()
    for name, suffix in [('loopcheck', 'js'), ('circuitledger', 'mjs'), ('braidlab', 'mjs')]:
        project = ROOT / name
        cases = sorted(p.relative_to(project).as_posix() for p in (project / 'tests').glob('*.test.' + suffix))
        if not cases:
            raise ValueError(f'No tests found for {name}')
        run(project, 'node', '--test', *cases)
    run(ROOT / 'braidlab', sys.executable, 'scripts/validate_scipy.py')
    amp = ROOT / 'bass-head-revb'
    check_parts(amp)
    for row in (amp / 'MANIFEST_SHA256.txt').read_text().splitlines():
        digest, name = row.split('  ', 1)
        if hashlib.sha256((amp / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Reference design file changed: ' + name)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / 'revb'
        shutil.copytree(amp, copy)
        schematic = 'kicad/Bass_Head_RevB.kicad_sch'
        if args.kicad:
            run(copy, 'kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                '-o', 'verification/Bass_Head_RevB.xml', schematic)
            run(copy, 'kicad-cli', 'sch', 'erc', '--format', 'json', '--exit-code-violations',
                '-o', 'verification/ERC.json', schematic)
        run(copy, sys.executable, 'verify_design.py')
        run(copy, sys.executable, 'verify_eq.py')
        result = json.loads((copy / 'verification/design_results.json').read_text())
        wiring = result['connectivity']
        if (wiring['checked_pins'] != 473 or wiring['component_count'] != 157 or
                any(wiring[key] for key in ('erc_errors','erc_warnings','mismatches','uncovered_exported_pins'))):
            raise ValueError('RevB connectivity or ERC regression')
        cases = result['exported_netlist_AC']['cases']
        if len(cases) != 4 or any(c['frequencies'] != 150 or not (0 <= c['max_complex_relative_error'] < 2e-6)
                                  for c in cases):
            raise ValueError('RevB AC sweep regression')
        eq = json.loads((copy / 'verification/eq_results.json').read_text())
        for key, expected in [('low_b_hpf_db_wide',-1.5125),('low_b_hpf_db_tight',-5.8995)]:
            if not abs(eq[key] - expected) < 0.001:
                raise ValueError('RevB filter response regression')
    print('All portfolio checks passed.')


if __name__ == '__main__':
    main()
