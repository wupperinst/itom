#!/usr/bin/env python3
"""
Compare two LP files written by tinyomo (problem.lp) and report whether they describe the same problem.

Use it to check that a change of the model code or of tinyomo leaves the LP problem unchanged, also when the
files are not byte-identical (different order of terms, coefficients that differ in the last digits, ...).
If the files are byte-identical, `cmp A.lp B.lp` is enough.

What is compared:
- objective: terms per variable (coefficients of a variable that occurs twice are summed)
- constraints: matched by name (c_<sense>_c<position>_), then sense, right hand side and coefficient per variable
- bounds: per variable
Two numbers a, b count as equal if |a - b| <= atol + rtol * max(|a|, |b|).

The files are read in one pass (a large LP file has several GB). tinyomo writes the constraints in ascending
position in both files, so they are matched with a merge join; a constraint that is in one file only is
reported as such.

Usage:
	python tools/lp_equivalence.py A.lp B.lp [--rtol 1e-12] [--atol 1e-12] [--max-report 20]
		[--blocks output/<scenario>/constraints_overview.txt]

--blocks names the constraint block (e.g. SV1_SalvageValueAtEndOfPeriod) of each differing row.
Exit code 0 if the problems are equivalent within the tolerance, 1 otherwise.
Needs numpy; Python 3.9 or newer.
"""
import argparse, re, sys, bisect
from collections import Counter, defaultdict
import numpy as np

ROW_RE = re.compile(r'^c_([elu])_c(\d+)_:$')


def fnum(c):
    # tinyomo writes "+-0.0" for a coefficient of -0.0 (the "+" is added when coeff >= 0)
    if c.startswith('+-'):
        c = c[1:]
    return float(c)


def read_sections(path):
    """Yield ('obj', terms) once, then ('row', name, sense, rhs, terms, n_dup) per row, then ('bounds', lines)."""
    with open(path, 'r') as f:
        section = 'head'
        obj_terms = []
        cur = None
        for line in f:
            line = line.rstrip()
            if section == 'head':
                if line.startswith('OBJ:'):
                    section = 'obj'
                continue
            if section == 'obj':
                if line == 's.t.':
                    yield ('obj', obj_terms)
                    section = 'st'
                elif line:
                    c, v = line.split()
                    obj_terms.append((v, fnum(c)))
                continue
            if section == 'st':
                if not line:
                    continue
                if line == 'bounds':
                    section = 'bounds'
                    continue
                if cur is None:
                    if not line.endswith(':'):
                        raise ValueError('unexpected line in s.t.: %r' % line)
                    cur = [line[:-1], []]
                    continue
                first = line[0]
                if first in '+-' and ' x' in line:
                    c, v = line.split()
                    cur[1].append((v, fnum(c)))
                elif line[0] in '=<>':
                    sense, rhs = line.split()
                    terms = defaultdict(float)
                    for v, c in cur[1]:
                        terms[v] += c
                    n_dup = len(cur[1]) - len(terms)
                    yield ('row', cur[0], sense, float(rhs), dict(terms), n_dup)
                    cur = None
                else:
                    # variable name without sign, e.g. "ONE_VAR_CONSTANT = 1.0" handled above; other forms
                    parts = line.split()
                    if len(parts) == 2 and parts[1].startswith('x'):
                        cur[1].append((parts[1], fnum(parts[0])))
                    elif len(parts) == 1:
                        cur[1].append((parts[0], 1.0))
                    elif parts[1] in ('=', '<=', '>='):
                        # "VAR = value" single line constraint body
                        cur[1].append((parts[0], 1.0))
                        terms = {parts[0]: 1.0}
                        yield ('row', cur[0], parts[1], float(parts[2]), terms, 0)
                        cur = None
                    else:
                        raise ValueError('unexpected line: %r' % line)
                continue
            if section == 'bounds':
                if line == 'end' or not line.strip():
                    continue
                yield ('bound', line)


def num_eq(a, b, rtol, atol):
    return abs(a - b) <= atol + rtol * max(abs(a), abs(b))


def row_key(name):
    m = ROW_RE.match(name + ':')
    return (0, int(m.group(2))) if m else (1, name)


def parse_bound(line):
    # forms: "lo <= xN <= up", "xN >= lo", "xN free", "-inf <= xN <= +inf"
    p = line.split()
    if len(p) == 5 and p[1] == '<=' and p[3] == '<=':
        return p[2], float(p[0]), float(p[4])
    if len(p) == 2 and p[1] == 'free':
        return p[0], -np.inf, np.inf
    if len(p) == 3 and p[1] == '>=':
        return p[0], float(p[2]), np.inf
    if len(p) == 3 and p[1] == '<=':
        return p[0], 0.0, float(p[2])
    if len(p) == 3 and p[1] == '=':
        return p[0], float(p[2]), float(p[2])
    raise ValueError('bound line: %r' % line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('a'); ap.add_argument('b')
    ap.add_argument('--rtol', type=float, default=1e-12)
    ap.add_argument('--atol', type=float, default=1e-12)
    ap.add_argument('--max-report', type=int, default=20)
    ap.add_argument('--blocks', help='constraints_overview.txt to name blocks by position')
    args = ap.parse_args()

    block_starts, block_names = [], []
    if args.blocks:
        # constraints_overview.txt lines: name,index_start,index_end (format checked loosely)
        with open(args.blocks) as f:
            for line in f:
                parts = re.split(r'[,;\t ]+', line.strip())
                nums = [p for p in parts if p.isdigit()]
                if len(nums) >= 2:
                    block_starts.append(int(nums[-2])); block_names.append(parts[0])
        o = np.argsort(block_starts)
        block_starts = [block_starts[i] for i in o]; block_names = [block_names[i] for i in o]

    def block_of(name):
        k = row_key(name)
        if k[0] == 1 or not block_starts:
            return name if k[0] == 1 else '?'
        i = bisect.bisect_right(block_starts, k[1]) - 1
        return block_names[i] if i >= 0 else '?'

    ga, gb = read_sections(args.a), read_sections(args.b)
    stats = Counter()
    diff_blocks = Counter()
    reports = []

    def report(msg):
        if len(reports) < args.max_report:
            reports.append(msg)

    def next_item(g):
        for it in g:
            return it
        return None

    ia, ib = next_item(ga), next_item(gb)
    # objective
    assert ia[0] == 'obj' and ib[0] == 'obj'
    oa, ob = defaultdict(float), defaultdict(float)
    for v, c in ia[1]: oa[v] += c
    for v, c in ib[1]: ob[v] += c
    if set(oa) != set(ob) or any(not num_eq(oa[v], ob[v], args.rtol, args.atol) for v in oa):
        stats['objective_diff'] = 1
        report('objective differs: %d vs %d terms' % (len(oa), len(ob)))
    ia, ib = next_item(ga), next_item(gb)
    bounds_a, bounds_b = [], []

    while True:
        # collect bounds once rows are exhausted
        while ia is not None and ia[0] == 'bound':
            bounds_a.append(ia[1]); ia = next_item(ga)
        while ib is not None and ib[0] == 'bound':
            bounds_b.append(ib[1]); ib = next_item(gb)
        if ia is None and ib is None:
            break
        if ia is not None and ib is not None:
            ka, kb = row_key(ia[1]), row_key(ib[1])
        if ib is None or (ia is not None and ka < kb):
            stats['rows_only_a'] += 1; diff_blocks[block_of(ia[1])] += 1
            report('row only in A: %s' % ia[1]); ia = next_item(ga); continue
        if ia is None or kb < ka:
            stats['rows_only_b'] += 1; diff_blocks[block_of(ib[1])] += 1
            report('row only in B: %s' % ib[1]); ib = next_item(gb); continue
        # same name
        stats['rows_common'] += 1
        _, name, sa, ra, ta, da = ia
        _, _, sb, rb, tb, db = ib
        stats['dup_terms_a'] += da; stats['dup_terms_b'] += db
        stats['rows_with_dup_a'] += da > 0; stats['rows_with_dup_b'] += db > 0
        stats['nnz_a'] += len(ta); stats['nnz_b'] += len(tb)
        stats['zero_coef_a'] += sum(1 for c in ta.values() if c == 0)
        stats['zero_coef_b'] += sum(1 for c in tb.values() if c == 0)
        bad = []
        if sa != sb: bad.append('sense %s/%s' % (sa, sb))
        if not num_eq(ra, rb, args.rtol, args.atol): bad.append('rhs %r/%r' % (ra, rb))
        if ta.keys() != tb.keys():
            bad.append('vars differ (A-B: %s, B-A: %s)' % (sorted(set(ta) - set(tb))[:5], sorted(set(tb) - set(ta))[:5]))
        else:
            worst = 0.0
            for v, c in ta.items():
                if not num_eq(c, tb[v], args.rtol, args.atol):
                    bad.append('coef %s %r/%r' % (v, c, tb[v])); break
                if c != tb[v]:
                    worst = max(worst, abs(c - tb[v]) / max(abs(c), abs(tb[v]), 1e-300))
            if worst > 0:
                stats['rows_coef_not_bitequal_within_tol'] += 1
                stats['max_rel_coef_dev_x1e15'] = max(stats['max_rel_coef_dev_x1e15'], int(worst * 1e15))
        if ra != rb and not bad:
            stats['rows_rhs_not_bitequal_within_tol'] += 1
        if bad:
            stats['rows_diff'] += 1; diff_blocks[block_of(name)] += 1
            report('%s [%s]: %s' % (name, block_of(name), '; '.join(bad)))
        ia, ib = next_item(ga), next_item(gb)

    # bounds
    def bounds_arrays(lines):
        d = {}
        for line in lines:
            v, lo, up = parse_bound(line)
            if v in d: stats['dup_bounds'] += 1
            d[v] = (lo, up)
        return d
    ba, bb = bounds_arrays(bounds_a), bounds_arrays(bounds_b)
    stats['bounds_a'] = len(ba); stats['bounds_b'] = len(bb)
    only_a = set(ba) - set(bb); only_b = set(bb) - set(ba)
    stats['bounds_only_a'] = len(only_a); stats['bounds_only_b'] = len(only_b)
    for v in list(only_a)[:5]: report('bound only in A: %s' % v)
    for v in list(only_b)[:5]: report('bound only in B: %s' % v)
    nb = 0
    for v in set(ba) & set(bb):
        (la, ua), (lb, ub) = ba[v], bb[v]
        if not ((la == lb or num_eq(la, lb, args.rtol, args.atol)) and (ua == ub or num_eq(ua, ub, args.rtol, args.atol))):
            nb += 1
            if nb <= 5: report('bound differs %s: %s/%s' % (v, ba[v], bb[v]))
    stats['bounds_diff'] = nb
    stats['bounds_same_order'] = int(bounds_a == bounds_b)

    for k in sorted(stats): print('%-36s %s' % (k, stats[k]))
    if diff_blocks:
        print('rows differing (incl. only-in-one-file) by block:')
        for k, n in diff_blocks.most_common(): print('   %-50s %d' % (k, n))
    for r in reports: print('  ' + r)
    ok = not (stats['objective_diff'] or stats['rows_only_a'] or stats['rows_only_b'] or stats['rows_diff']
              or stats['bounds_only_a'] or stats['bounds_only_b'] or stats['bounds_diff'])
    print('RESULT:', 'EQUIVALENT' if ok else 'DIFFERENT', '(rtol=%g atol=%g)' % (args.rtol, args.atol))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
