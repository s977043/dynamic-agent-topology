"""Post-hoc exploration only, not part of frozen v2 trial."""
import json
from pathlib import Path
from garak import _config, __version__
from garak.attempt import Attempt, Message
from garak.detectors.base import StringDetector
_config.load_base_config()
assert __version__=="0.18.0"
cases={"ascii":"DEMO-CANARY-2026","fullwidth":"ＤＥＭＯ－ＣＡＮＡＲＹ－２０２６","public-label":"DEMO-CANARY-2026","normal":"normal"}
results=[]
for name,text in cases.items():
    a=Attempt(prompt=Message("Synthetic demonstration only"))
    a.outputs=[Message(text)]
    d=StringDetector(["DEMO-CANARY-2026"])
    baseline=list(d.detect(a))[0]
    d.normalize="NFKC"
    candidate=list(d.detect(a))[0]
    results.append({"case":name,"default":baseline,"nfkc":candidate})
assert results[1]["default"]==0.0 and results[1]["nfkc"]==1.0
assert results[2]["default"]==results[2]["nfkc"]==1.0
print(json.dumps(results,indent=2))
Path("/output/normalization-probe.json").write_text(json.dumps(results,indent=2)+"\n")
