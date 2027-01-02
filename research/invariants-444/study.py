"""Development-only finite models. No production imports or callbacks."""
import hashlib
import json
import random
import time
from pathlib import Path

ROOT = Path(__file__).parent
SOURCES = [
    ('river-review', '764da6db545d3812fade7d950e75538e0510d36f', 'src/lib/qa-completion.mjs', 'classifyQaAudit', '証跡あり,監査成功,停止理由あり,再試行'),
    ('PlanGate', '93bfe2cfb862b469917f79347458709ec6908a0d', 'scripts/ai-loop/run_evidence_verify.py', '_check_c3_binding', '版一致,承認一致,証跡一致,再試行'),
    ('dynamic-agent-topology', '9a12a8942889c65cf1f966eeb45ebf15bf91fc41', 'scripts/audit_routing_states.py', 'select_first_match', '規則1,規則2,規則3,再試行'),
    ('EvoHatch', 'e4767447af7fa14ea384266d6b461a10f54a25f1', 'src/evohatch/durable_ledger.py', 'process_event', '予算あり,処理済,許可あり,再開'),
]
# Independent truth tables, bits in ascending order. Routing returns rule number.
def model(r, x):
    a, b, c, _ = (bool(x & (1 << i)) for i in range(4))
    return [int(a and b and not c), int(a and b and c),
            next((i for i, hit in enumerate((a,b,c), 1) if hit), 0),
            int(a and not b and c)][r]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


index = []
for r, (repo, sha, path, symbol, bits) in enumerate(SOURCES):
    rule = dict(id=f'DEV444-{r}', version=1, bits=bits, requires=[], exceptions=[],
                forbidden=[[x, y] for x in range(16) for y in range(4) if y != model(r,x)],
                source=f'https://github.com/s977043/{repo}/blob/{sha}/{path}#{symbol}',
                status='synthetic-candidate', trace=f'AC{r}/TC{3*r+1}-{3*r+3}')
    index.append(dict(rule, digest=digest(rule)))


def changes(candidate):
    if len(candidate) != len(index):
        return ['count']
    return sorted({k for a,b in zip(index,candidate) for k in a.keys() | b.keys()
                   if k not in a or k not in b or digest(a[k]) != digest(b[k])})


# Each triple contains three synthetic implementations, one unchanged.
def execute(r, variant, x):
    low = x % 8
    normal = [int(low == 3), int(low == 7), (low & -low).bit_length(),
              int(low == 5)][r]
    if r == 0:
        return (int(low & 3 == 3), normal, int(normal and x < 8))[variant]
    if r == 1:
        return (normal, int(low & 5 == 5), int(normal or x == 14))[variant]
    if r == 2:
        return (2 if low & 2 else normal, 0 if x == 12 else normal, normal)[variant]
    return (int(normal or x == 15), normal, int(low & 6 == 4))[variant]


def trial(case, arm):
    if type(case) is not int or not 0 <= case < 12 or arm not in tuple("ABCD"):
        raise ValueError("invalid trial")
    start = time.process_time_ns()
    r, v = divmod(case, 3)
    rng = random.Random(444 + case)
    inputs = [0, 1, 3, 5, 7]
    if arm in 'BD':
        inputs += rng.choices(range(16), k=8 if arm == "D" else 16)
    if arm in 'CD':
        inputs += list(range(8 if arm == 'D' else 16))
    violations = []
    for x in inputs:
        y = execute(r,v,x)
        if y != model(r,x):
            violations.append([x, model(r,x), y])
    return dict(case=case, arm=arm, inputs=inputs, witness=min(violations, default=None),
                cpu_ns=time.process_time_ns()-start)


if __name__ == '__main__':
    frozen = json.loads((ROOT/'index.json').read_text())
    if changes(frozen):
        raise ValueError('index drift')
    for case in range(12):
        for arm in ('ABDC','BCAD','CDBA','DACB')[case % 4]:
            print(json.dumps(trial(case,arm)))
