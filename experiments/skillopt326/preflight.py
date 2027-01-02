"""Shadow only. Validate four dry observations, never release a live job."""
import json
from pathlib import Path
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent
schema = json.loads((ROOT.parents[1] / "schemas/run-observation.schema.json").read_text())
validator = Draft202012Validator(schema, format_checker=FormatChecker())


def fixture(arm):
    return dict(apiVersion="dat/v1alpha2", kind="RunObservation",
                metadata=dict(observationId="mock-"+arm, project="skillopt-shadow", datVersion="68c204b"),
                startedAt="unknown", endedAt="unknown", wallClockMs="unknown",
                goalRecorded=True, outcome="interrupted", interruptionKind="environment",
                outcomeReason="synthetic preflight only", usage=dict(totalTokens="unknown", costUsd="unknown"),
                runtime="unknown", model="unknown", topologyEquivalent="unknown",
                topologyBasis={k: "unknown" for k in schema["properties"]["topologyBasis"]["required"]},
                tasks=dict(total=1, delegated=0), agentInvocations=0, artifacts=[], reviews=[],
                rework=dict(count=0), humanInterventions=[])


def absent(value):
    return not isinstance(value, str) or value.strip().lower() in ("", "unknown")


def gaps(record):
    if not validator.is_valid(record):
        return ["schema"]
    missing = []
    for key in ("startedAt", "endedAt", "wallClockMs", "runtime", "model"):
        if record[key] == "unknown":
            missing.append(key)
    if record["runtime"] != "unknown" and any(absent(x.get("version")) or absent(x.get("name")) for x in record["runtime"]):
        missing.append("runtimeVersion")
    if record["model"] != "unknown" and any(absent(x["id"]) or absent(x.get("effort")) for x in record["model"]):
        missing.append("modelDetail")
    if not {"startedAt", "endedAt"} & set(missing):
        start, end = [datetime.fromisoformat(record[k].upper().replace("Z","+00:00")) for k in ("startedAt","endedAt")]
        if start >= end or not record["wallClockMs"]:
            missing.append("timeOrder")
    if record.get("usage", {}).get("totalTokens", "unknown") in ("unknown", 0):
        missing.append("tokens")
    if record["outcome"] != "completed" or record["agentInvocations"] != 1:
        missing.append("execution")
    if not record["artifacts"] or any(absent(x["ref"]) for x in record["artifacts"]):
        missing.append("outputRef")
    return missing


if __name__ == "__main__":
    for arm in "ABCD":
        record = fixture(arm)
        validator.validate(record)
        print(arm, "synthetic schema OK; HOLD", gaps(record))

