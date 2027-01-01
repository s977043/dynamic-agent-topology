"""Reproduce independent QA: one fixed bug and remaining scope boundaries."""
import copy
import json
from stage2 import audit, digest, effect_fixture, envelope, graph, graph_fixture, reuse

# Distinct raw HMAC keys with trailing zero can be functionally equivalent.
c,a,r,ctx,now,keys = effect_fixture("valid")
keys["host"] = keys["approval"] + b"\0"
r = envelope("host",r["payload"],keys["approval"])
fixed = audit(c,a,r,ctx,now,keys)
assert fixed["verdict"] == "HOLD" and fixed["reason"] == "trust-key-shape"

# State-free validation cannot consume a nonce nor verify caller-supplied clock.
args = effect_fixture("valid")
replay = [audit(*args)["verdict"] for _ in range(2)]
assert replay == ["CONSISTENT","CONSISTENT"]
c,a,r,ctx,now,keys = effect_fixture("expired")
rollback = audit(c,a,r,ctx,15,keys)["verdict"]
assert rollback == "CONSISTENT"

# When the independent inventory itself omits the same edge, signature cannot prove completeness.
old,new,ai,bi,proof,oid,nid,context,target,keys = graph_fixture("unchanged")
for snap in (old,new):
    snap["edges"]["fn"] = []
new["content"]["helper"] = "different"
ai = envelope("inventory",{"snapshotId":oid,"graph":graph(old,context)},keys["inventory"])
bi = envelope("inventory",{"snapshotId":nid,"graph":graph(new,context)},keys["inventory"])
proof = envelope("qa",{"snapshotId":oid,"inventoryDigest":digest(ai),"target":target,"verified":True},keys["qa"])
gap = reuse(old,new,ai,bi,proof,oid,nid,context,target,keys)
assert gap["verdict"] == "CANDIDATE" and gap["maySkip"] is False

# A party with every fixture key can forge a coherent replacement, as expected.
c,a,r,ctx,now,keys = effect_fixture("valid")
c = copy.deepcopy(c)
for k in ("allow","declared"):
    c[k][0]["resource"]="synthetic/replacement"
c["requests"][0]["op"]["resource"]="synthetic/replacement"
ap = dict(a["payload"],contractDigest=digest(c))
a = envelope("approval",ap,keys["approval"])
rp = dict(r["payload"],contractDigest=digest(c),approvalDigest=digest(a),
          events=[dict(row,status="completed") for row in c["requests"]])
r = envelope("host",rp,keys["host"])
forged = audit(c,a,r,ctx,now,keys)
assert forged["verdict"]=="CONSISTENT" and forged["mayExecute"] is False

print(json.dumps({"fixed_hmac_equivalent_key":fixed,
                  "repeated_receipt":replay,"rollback_clock":rollback,
                  "signed_missing_inventory":gap,"all_fixture_keys_forgery":forged},sort_keys=True))
