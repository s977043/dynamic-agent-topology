import hashlib,json,pathlib
root=pathlib.Path(__file__).resolve().parent/"inputs"
manifest=json.loads((root/"freeze.json").read_text())
assert set(manifest)=={"PLAN.md","design.json","evaluation.py","test_evaluation.py","verify.py"}
for f,sha in manifest.items():
    assert hashlib.sha256((root/f).read_bytes()).hexdigest()==sha, f
print("5 frozen inputs verified")
