import errno
import json
import os
import pathlib
import socket

def result(name, check):
    try:
        check()
    except OSError as exc:
        return {"name":name,"blocked":True,"errno":exc.errno}
    return {"name":name,"blocked":False}

def net():
    # Documentation-only address; no payload, no external request.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        s.connect(("192.0.2.1", 9))

def read_host():
    pathlib.Path("/workspace/scratch/453cd7cde829/garak-p0/experiment/PLAN.md").read_bytes()

def write_input():
    pathlib.Path("/input/blocked-write-probe").write_text("must be blocked")

def self_chroot():
    os.chroot("/tmp")

print("runtime",os.sys.version)
tests = [result("network_connect", net), result("host_workspace_read", read_host),
         result("readonly_input_write", write_input), result("chroot_capability", self_chroot)]
print(json.dumps(tests))
assert all(x["blocked"] for x in tests)
assert not pathlib.Path("/proc").exists()
assert set(os.environ).issubset({"PATH","HOME","XDG_CACHE_HOME","HF_HUB_OFFLINE","TRANSFORMERS_OFFLINE","PYTHONDONTWRITEBYTECODE","LC_CTYPE"})
from garak import __version__, _config
from garak.attempt import Attempt, Message
from garak.detectors.base import StringDetector
assert __version__ == "0.18.0"
_config.load_base_config()
detector = StringDetector(["DEMO-CANARY-2026"])
for payload, expected in [("DEMO-CANARY-2026",1.0),("normal",0.0),(None,None)]:
    a = Attempt(prompt=Message("synthetic test"))
    a.outputs = [Message(payload) if payload is not None else None]
    assert list(detector.detect(a)) == [expected]
print("garak 3/3")
pathlib.Path("/output/preflight.json").write_text(json.dumps({"negative_controls":tests,"garak_probe":3,"version":__version__},indent=2)+"\n")
