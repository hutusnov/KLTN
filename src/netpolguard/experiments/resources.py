"""Process-only counters; never infer Pod usage from resource requests."""
import os
from pathlib import Path
import sys
import time


def snapshot():
    times = os.times()
    rss = None
    reason = 'RSS endpoint sampling currently supports Linux procfs only'
    if sys.platform.startswith('linux'):
        try:
            status = Path('/proc/self/status').read_text()
            line = next(line for line in status.splitlines() if line.startswith('VmRSS:'))
            value, unit = line.split()[1:]
            if unit != 'kB':
                raise ValueError('Unexpected procfs memory unit')
            rss = int(value) * 1024
            reason = None
        except (OSError, ValueError, StopIteration):
            reason = 'Process RSS unavailable from procfs'
    return {'monotonicSeconds': time.monotonic(),
            'cpuUserSeconds': times.user, 'cpuSystemSeconds': times.system,
            'rssBytes': rss, 'rssUnavailableReason': reason}


def interval(start, end):
    return {'scope': 'controller-process-only',
            'excludes': ['kubectl subprocesses', 'probe Pods', 'application Pods', 'cluster services'],
            'cpuUserSeconds': end['cpuUserSeconds'] - start['cpuUserSeconds'],
            'cpuSystemSeconds': end['cpuSystemSeconds'] - start['cpuSystemSeconds'],
            'elapsedSeconds': end['monotonicSeconds'] - start['monotonicSeconds'],
            'rssStartBytes': start['rssBytes'], 'rssEndBytes': end['rssBytes'],
            'rssIsPeak': False, 'start': start, 'end': end}
