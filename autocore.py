#!/usr/bin/env python3
"""Generate one mining worker per allowed physical core using Linux sysfs."""
import os
from pathlib import Path


def parse_list(value):
    result = set()
    for item in value.strip().split(','):
        fields = item.split('-')
        if len(fields) == 1:
            result.add(int(fields[0]))
        elif len(fields) == 2:
            a, b = map(int, fields)
            if a < 0 or b < a: raise ValueError('Invalid CPU range')
            result.update(range(a, b+1))
        else: raise ValueError('Invalid CPU list')
    if not result or min(result) < 0: raise ValueError('Invalid CPU list')
    return result


def physical_cores(root=Path('/sys/devices/system/cpu'), allowed=None):
    allowed = set(os.sched_getaffinity(0) if allowed is None else allowed)
    if not allowed: raise ValueError('No permitted CPUs')
    groups = {}
    for cpu in sorted(allowed):
        group = frozenset(parse_list((root/f'cpu{cpu}'/'topology/thread_siblings_list').read_text()) & allowed)
        if cpu not in group: raise ValueError(f'Inconsistent SMT topology for CPU {cpu}')
        groups[cpu] = group
    for cpu, group in groups.items():
        if any(groups.get(s) != group for s in group):
            raise ValueError(f'Inconsistent sibling groups for CPU {cpu}')
    return sorted({min(group) for group in groups.values()}), sorted(allowed)


def profiles(cores, mode):
    if mode == 'physical-rx':
        return {'rx': list(cores), 'rx/wow': list(cores), 'rx/0': list(cores),
                'rx/arq': 'rx/wow', 'rx/keva': 'rx/wow'}
    # Conservative intensity for CN variants; GhostRider uses its native
    # intensity-8 profile format. These profiles are experimental, not a tuner.
    result = {'*': list(cores), 'rx': list(cores), 'rx/0': list(cores),
              'rx/wow': list(cores), 'rx/arq': 'rx/wow', 'rx/keva': 'rx/wow',
              'argon2': list(cores), 'panthera': list(cores), 'flex': list(cores),
              'cn/0': False, 'cn-lite/0': False}
    for name in ('cn','cn-lite','cn-heavy','cn-pico','cn/gpu'):
        result[name] = [[1,c] for c in cores]
    result['ghostrider'] = [[8,c] for c in cores]
    return result
