"""Replay one completed balanced installed RAM job with Python 3.10+.

gh run view RUN_ID --job JOB_ID --log > job.log
python replay-installed-ram.py --rest 22 job.log

Use the job's --rest interval in seconds. Check installer hash, job success
and arm definitions separately. No installer or browser is executed here.
"""
import argparse
from itertools import permutations
import json
from math import isfinite
from pathlib import Path
import re
from statistics import median


def idle_mean(row, seconds):
    if row.get('restSeconds', seconds) != seconds or row.get('idleSamplesComplete', 1) != 1:
        raise ValueError('Incomplete samples or incorrect --rest')
    # Piecewise linear integration over the nominal USS sampling grid.
    # Historical jobs stopped taking intermediate samples after 24 seconds.
    stop = seconds if 'restSecCPU' in row else min(25, seconds)
    times = [0, *range(6, stop, 6), seconds]
    names = ['switchUSS', *(f'uss{t}' for t in times[1:-1]), 'restUSS']
    if {k for k in row if re.fullmatch(r'uss\d+', k)} != set(names[1:-1]):
        raise ValueError('Unexpected or missing sample. Check --rest.')
    points = [row[k] for k in names]
    if any(not isfinite(x) or x <= 0 for x in points):
        raise ValueError('Invalid resident memory reading')
    area = sum((times[i]-times[i-1])*(points[i]+points[i-1])/2
               for i in range(1, len(times)))
    mean = area / seconds
    if 'meanFirst30USS' in row or 'meanAfter30USS' in row:
        if seconds <= 30 or 30 not in times:
            raise ValueError('Unexpected split USS metrics')
        head = sum((times[i]-times[i-1])*(points[i]+points[i-1])/2
                   for i in range(1,len(times)) if times[i] <= 30)
        if abs(row['meanFirst30USS']-head/30) > 0.00011 or abs(row['meanAfter30USS']-(area-head)/(seconds-30)) > 0.00011:
            raise ValueError('Split USS means disagree with samples')
    # CI rounds each reading and the independently computed mean to 4 places.
    if 'meanRestUSS' in row and not (abs(row['meanRestUSS']-mean) <= 0.00011):
        raise ValueError('Logged mean disagrees with samples')
    return mean


def read_blocks(lines, seconds):
    trials = []
    for line in lines:
        match = re.search(r'\bRESULT\s+([ABC])\s+(\{.*\})\s*$', line)
        if match:
            arm, payload = match.groups()
            row = json.loads(payload)
            row['meanRestUSS'] = idle_mean(row, seconds)
            roles = ('restParentUSS', 'restTabUSS', 'restOtherUSS')
            if any(k in row for k in roles):
                if not all(k in row and isfinite(row[k]) and row[k] >= 0 for k in roles):
                    raise ValueError('Incomplete or invalid role memory counters')
                if abs(sum(row[k] for k in roles)-row['restUSS']) > 0.00021:
                    raise ValueError('Role memory does not sum to total private resident')

            if 'restSecCPU' in row:
                parts = [row['activeSecCPU'], row['restSecCPU']]
                if seconds > 18:
                    head, tail = row['first18SecCPU'], row['tailSecCPU']
                    if not (head >= 0 and tail >= 0 and abs(head+tail-parts[1]) <= 0.00016):
                        raise ValueError('Invalid split idle CPU counters')
                if not (min(parts) >= 0 and abs(sum(parts)-row['activePlusRestSecCPU']) <= 0.00016):
                    raise ValueError('Invalid active and idle CPU counters')
            trials.append((arm, row))
    if len(trials) == 12 and all(a in 'AB' for a, _ in trials):
        orders = [trials[i][0]+trials[i+1][0] for i in range(0, 12, 2)]
        if sorted(orders) != ['AB']*3 + ['BA']*3:
            raise ValueError('Need three pairs in each launch order')
        return [dict(trials[i:i+2]) for i in range(0, 12, 2)]
    orders = [''.join(a for a, _ in trials[i:i+3]) for i in range(0, len(trials), 3)]
    if sorted(orders) != sorted(''.join(p) for p in permutations('ABC')):
        raise ValueError('Need one job with all six distinct three-arm blocks')
    return [dict(trials[i:i+3]) for i in range(0, 18, 3)]


def compare(blocks, base, allow_incomplete=False):
    if not allow_incomplete and any('decodeReadyMs' in row and 'revisitSecCPU' not in row
           for block in blocks for row in block.values()):
        raise ValueError('Incomplete revisit CPU counters')
    if base not in blocks[0]:
        raise ValueError('Missing baseline arm')
    for arm in sorted(blocks[0]):
        if arm == base:
            continue
        for key in ('meanRestUSS', 'restUSS', 'restCPU', 'activeSecCPU', 'backMs',
                    'revisitMs', 'revisitSwitchMs', 'decodeReadyMs', 'frameWaitMs',
                    'revisitSecCPU', 'repeatDownloads', 'restSecCPU', 'activePlusRestSecCPU',
                    'first18SecCPU', 'tailSecCPU', 'mae320', 'mae480', 'rms320', 'rms480',
                    'idleMiB', 'lateMiB', 'restMiB', 'addedMiB', 'closedMiB',
                    'switchUSS', 'privateResidentMiB', 'returnMs', 'firstPassMs',
                    'slowestMs', 'loadSecCPU', 'switchSecCPU', 'scrollSecCPU',
                    'heapWorkMs', 'heapWorkMaxMs', 'downloads',
                    'restParentUSS', 'restTabUSS', 'restOtherUSS', 'meanFirst30USS', 'meanAfter30USS'):
            if key not in ('meanRestUSS', 'restUSS', 'restCPU', 'activeSecCPU', 'backMs') and not any(
                    key in b[a] for b in blocks for a in (arm, base)):
                continue
            delta = [b[arm][key]-b[base][key] for b in blocks if key in b[arm] and key in b[base]]
            if len(delta) != 6 and allow_incomplete and key in (
                    'revisitSecCPU', 'restParentUSS', 'restTabUSS', 'restOtherUSS'):
                print(f'INCOMPLETE {arm} vs {base} {key} {len(delta)} of 6; no delta')
                continue
            if len(delta) != 6 or not all(map(isfinite, delta)):
                raise ValueError(f'Incomplete or invalid {key} comparison')
            # Sensitivity to dropping one block, not a confidence interval.
            omitted = [median(delta[:i]+delta[i+1:]) for i in range(6)]
            yield (arm, base, key, median(delta), sum(d < 0 for d in delta),
                   min(omitted), max(omitted))


def verify_logged(lines, base):
    raw = []
    medians, reported = {}, {}
    for line in lines:
        match = re.search(r'\bRESULT\s+([ABC])\s+(\{.*\})\s*$', line)
        if match:
            raw.append((match[1], json.loads(match[2])))
        match = re.search(r'\bMEDIAN\s+([ABC])\s+(\{.*\})\s*$', line)
        if match:
            if match[1] in medians:
                raise ValueError('Duplicate MEDIAN arm')
            medians[match[1]] = json.loads(match[2])
        match = re.search(r'\b([ABC]) minus ([ABC]) (\w+) (-?[\d.]+) lower in (\d+) of (\d+)\s*$', line)
        if match:
            arm, reference, key, delta, lower, count = match.groups()
            if (arm, reference, key) in reported:
                raise ValueError('Duplicate paired metric')
            reported[arm, reference, key] = (float(delta), int(lower), int(count))
    arms = set(a for a, _ in raw)
    if not any('PASS installed RAM trials' in line for line in lines):
        raise ValueError('Missing PASS marker')
    if set(medians) != arms or base not in arms or len(raw) != 6*len(arms):
        raise ValueError('Missing arm or incomplete measured records')
    by_arm = {a: [row for arm, row in raw if arm == a] for a in arms}
    for arm, values in medians.items():
        keys = set.intersection(*(set(row) for row in by_arm[arm])) - {'idleSamplesComplete'}
        if set(values) != keys:
            raise ValueError(f'Incomplete MEDIAN keys for {arm}')
        for key, value in values.items():
            if not isfinite(value) or abs(value-median(row[key] for row in by_arm[arm])) > 0.00011:
                raise ValueError(f'Incorrect MEDIAN for {arm}/{key}')
    required = {'meanRestUSS', 'restUSS', 'lateMiB', 'activePlusRestSecCPU',
                'backMs', 'returnMs', 'slowestMs'}
    for arm in arms - {base}:
        keys = {k for a, ref, k in reported if a == arm and ref == base}
        extra = {'heapWorkMs', 'heapWorkMaxMs'} if 'heapWorkMs' in medians[arm] else set()
        if not (required | extra) <= keys:
            raise ValueError(f'Incomplete paired result for {arm}')
    for (arm, ref, key), (value, lower, count) in reported.items():
        if ref != base or arm == base or arm not in arms or count != 6:
            raise ValueError('Unexpected paired result')
        delta = [a[key]-b[key] for a, b in zip(by_arm[arm], by_arm[ref], strict=True)]
        if not isfinite(value) or abs(value-median(delta)) > 0.00011 or lower != sum(d < 0 for d in delta):
            raise ValueError(f'Incorrect paired result for {arm}/{key}')
    return len(raw), len(reported)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--rest', type=int, required=True, choices=range(1, 61))
    parser.add_argument('--base', choices='ABC', default='B')
    parser.add_argument('--verify-logged', action='store_true')
    parser.add_argument('--allow-incomplete-optional', action='store_true')
    args = parser.parse_args()
    try:
        data = args.log.read_bytes()
        encoding = 'utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
        lines = data.decode(encoding).splitlines()
        blocks = read_blocks(lines, args.rest)
        report = list(compare(blocks, args.base, args.allow_incomplete_optional))
        if args.verify_logged:
            trials, metrics = verify_logged(lines, args.base)
            print(f'Verified {trials} measured rows and {metrics} reported paired metrics')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print('arm base metric paired_median lower_of_6 omit_one_min omit_one_max')
    for arm, base, key, change, lower, low, high in report:
        print(arm, base, key, f'{change:.4f}', lower, f'{low:.4f}', f'{high:.4f}')




