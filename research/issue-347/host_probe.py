"""#483/#484 offline plumbing only. Never execute a submission or start a model."""
import json
import subprocess
import tempfile
from pathlib import Path

# Trusted probe only. Namespace + chroot is not a hostile-code sandbox.
PROBE = """
import os, sys, json
root, sibling = sys.argv[1:]
ns = [os.readlink('/proc/self/ns/' + name) for name in ('user','net','pid')]
if os.getpid() != 1:
    raise RuntimeError('pid namespace missing')
os.chdir(root)
os.chroot('.')
if os.listdir('/') != ['task'] or os.path.exists(sibling):
    raise RuntimeError('unexpected visibility')
with open('/task') as f:
    task = f.read()
print(json.dumps([ns,task]))
"""


def isolated_checks():
    with tempfile.TemporaryDirectory() as base:
        paths = [Path(base) / str(i) for i in range(4)]
        for i, path in enumerate(paths):
            path.mkdir(mode=0o700)
            (path / 'task').write_text(f'canary-{i}')
        parent = [str(Path('/proc/self/ns', name).readlink())
                  for name in ('user', 'net', 'pid')]
        for i, path in enumerate(paths):
            result = subprocess.check_output(
                ['unshare', '-Urnpf', '/usr/bin/python3', '-I', '-S', '-c',
                 PROBE, path, paths[i-1] / 'task'],
                stdin=subprocess.DEVNULL, cwd=base, timeout=10, env={'PATH': '/usr/bin:/bin'})
            ns, value = json.loads(result)
            if value != f'canary-{i}' or any(a == b for a, b in zip(ns, parent)):
                raise RuntimeError('probe failed')
    return 4


def summarize(assignments, events):
    """One fresh thread and turn per role attempt. Only finalized snapshots.

    Trusted assignments map (slot, attempt, role) to (threadId, turnId).
    No retries dropped. Unknown monetary cost stays null. No ledger writes.
    """
    if not assignments or len({t for t, _ in assignments.values()}) != len(assignments):
        raise ValueError('empty or reused thread')
    pending = {pair: key for key, pair in assignments.items()}
    rows = {}
    observed = {}
    for event in events:
        if event['method'] == 'turn/completed':
            p = event['params']
            turn = p['turn']
            pair = p['threadId'], turn['id']
            if pair not in observed or turn['status'] not in ('completed', 'interrupted', 'failed'):
                raise ValueError('unexpected completion')
            rows[pending.pop(pair)] = dict(observed.pop(pair), status=turn['status'], cost=None)
            continue
        if event['method'] != 'thread/tokenUsage/updated':
            raise ValueError('wrong event')
        p = event['params']
        pair = p['threadId'], p['turnId']
        if not all(type(x) is str and x.strip() for x in pair) or pair not in pending or pair in observed:
            raise ValueError('unbound or duplicate snapshot')
        usage = p['tokenUsage']['total']
        names = ('inputTokens', 'outputTokens', 'cachedInputTokens',
                 'reasoningOutputTokens', 'totalTokens', 'cacheWriteInputTokens')
        counts = {name: usage[name] for name in names}
        if any(type(n) is not int or n < 0 for n in counts.values()):
            raise ValueError('invalid count')
        if (counts['totalTokens'] != counts['inputTokens'] + counts['outputTokens']
                or counts['totalTokens'] == 0
                or counts['reasoningOutputTokens'] > counts['outputTokens']
                or counts['cachedInputTokens'] or counts['cacheWriteInputTokens']):
            raise ValueError('inconsistent or cached usage')
        observed[pair] = counts
    if pending:
        raise ValueError('missing usage')
    return rows


if __name__ == '__main__':
    print('offline probes:', isolated_checks(), 'model trials: 0')
