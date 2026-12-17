"""Re-audit published small S2 pairs and count distinct relations, without pooling times."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from scripts.audit_s2_pair import audit, read, FULL, S2
from scripts.prepare_s2 import check

BASE = Path(__file__).resolve().parents[1] / 'docs/experiments'


def describe(universe, cases):
    selected = Counter()
    drifts = Counter()
    missed = Counter()
    for result in cases:
        skipped = set(result['untested'])
        reference = result['referenceDrift']
        check(skipped <= universe and reference.keys() <= universe, 'Unknown relation')
        tested = universe - skipped
        check(result['selectedDrift'].keys() <= tested, 'Unmeasured drift')
        selected.update(tested)
        drifts.update(reference.keys())
        missed.update(skipped & reference.keys())
    return dict(caseRelations=len(universe) * len(cases), measured=sum(selected.values()),
                untested=len(universe) * len(cases) - sum(selected.values()),
                distinctMeasured=len(selected), distinctNeverSelected=len(universe - selected.keys()),
                selectionCounts=dict(sorted(selected.items())), referenceDrifts=dict(sorted(drifts.items())),
                omittedDrifts=dict(sorted(missed.items())))


def run(roots):
    paths = [BASE / 's2-small-r1/pairs.csv', BASE / 's2-small-r23/pairs-r2.csv',
             BASE / 's2-small-r23/pairs-r3.csv']
    catalog, tams = {}, None
    for root in roots:
        inputs = {a: read(root / 'inputs' / a / 'tam.json') for a in ('teastore', 'online-boutique')}
        if tams is None:
            tams = inputs
        check(tams == inputs, 'TAM mismatch')
        for row in read(root / 'block.json')['rows']:
            folder = root / ('case%02d' % row['index'])
            if not (folder / 'verified.json').is_file():
                continue
            key = (row['round'], row['index'])
            check(key not in catalog, 'Repeated round and index')
            catalog[key] = (row['key'], folder)
    relations = {a + '/' + r['id']: r for a, t in tams.items() for r in t['relations']}
    check(len(relations) == 48, 'Expected 48 relations')
    rounds, by_case = {}, {}
    for number, path in enumerate(paths, start=1):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        check(len(rows) == len({r['case'] for r in rows}) == 18, path)
        results = {}
        for row in rows:
            case, folder = catalog.pop((number, int(row['index'])))
            check(case == row['case'], case)
            result = audit(folder, read(folder.parent / 'before.json'), tams)
            check(result == read(folder / 'verified.json'), folder)
            check(result['referenceDrift'] == json.loads(row['referenceDrift'])
                  and result['selectedDrift'] == json.loads(row['selectedDrift'])
                  and result['attempts'] == {FULL: int(row['fullAttempts']), S2: int(row['s2Attempts'])}
                  and len(result['untested']) == int(row['untestedCount']), case)
            results[case] = result
        rounds[number] = describe(set(relations), results.values())
        current = {k: sorted(relations.keys() - set(v['untested'])) for k, v in results.items()}
        if number == 1:
            by_case = current
        check(current == by_case, 'Selection changed between rounds')
    check(not catalog, 'Unpublished pair')
    return dict(rounds=rounds, selectedByCase=by_case,
                relations={k: relations[k] for k in rounds[1]['selectionCounts']})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('roots', nargs='+', type=Path)
    args = parser.parse_args()
    data = run(args.roots)
    with args.output.open('x', encoding='utf8', newline='') as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
        stream.write('\n')
