"""Synthetic only. No publication or product writes."""
from pathlib import Path
from lineage import assess
from test_shadow import screen
from bridge import probe
from test_bridge import pair
import json
import random

root = Path(__file__).parent
policy = (root/"protected.md").read_text()
pairs = [
    ("URL", "案内先は https://example.org/a です。", "/a ", "/b "),
    ("inline code", "設定は `dryRun` です。", "dryRun", "apply"),
    ("fenced code block", "例です。\n```js\nprint(1)\n```", "print(1)", "print(2)"),
    ("Front Matter", "---\ndraft: true\n---\n本文です。", "true", "false"),
    ("コマンド", "コマンドは npm test です。", "test", "start"),
    ("エラーメッセージ", "表示は ENOENT です。", "ENOENT", "EACCES"),
]
blog = []
for rule, text, old, new in pairs:
    if rule not in policy or old not in text:
        raise ValueError(rule)
    for candidate in [text.replace(old,new), text.replace("です。","です。\n")]:
        blog.append((text, candidate, old in candidate))
if sum(ok for _,_,ok in blog) != 6:
    raise ValueError("protected fragment")
reviews = json.loads((root/"cases.json").read_text())
review = [c["id"] for c in reviews if c["split"]=="comparison"]
from plan import schedule
slots = [("review",case,arm) for case,arm in schedule((root/"cases.json").read_bytes())]
blog_slots = [("blog",case,arm) for case in range(len(blog)) for arm in "ABCD"]
random.Random(548).shuffle(blog_slots)
slots.extend(blog_slots)
if len(set(slots)) != 96:
    raise ValueError("slots")
for domain in ("review","blog"):
    def row(key,kind,parents,**extra):
        return dict(id=key,kind=kind,parents=parents,expires="2027-02-01",scope=domain,
                    audience="public-synthetic",counterexample=False,**extra)
    records = [row(k,"episode",[],verified=True,source=k) for k in ("a","b")]
    records.extend([row("p","principle",["a","b"]),row("t","procedure",["p"])])
    def status():
        return assess(records,"t",domain,"2027-01-02")
    if status() != "candidate":
        raise ValueError("lineage")
    history = set()
    labels = {"sample":{"x"}}
    for expected in ("REJECT","REPEAT"):
        verdict = screen({"bounds"},["retry"],labels_as_lists := {"sample":["x"]},
                         labels_as_lists,labels,[],history)
        if verdict != expected:
            raise ValueError(verdict)
    records[0]["counterexample"] = True
    if status() != "review":
        raise ValueError("counterexample")
    for arm in "ABCD":
        probe(domain,arm,pair(100,1300)+pair(170,700))
    print(domain, "12 synthetic inputs, 48 planned slots, candidate/reject/repeat/review OK, 4 mock HOLD")
