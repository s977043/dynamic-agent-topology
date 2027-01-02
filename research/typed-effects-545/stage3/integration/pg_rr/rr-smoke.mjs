import assert from 'node:assert/strict';
import { generateKeyPairSync, sign } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

// Call pg_rr_smoke.py to verify all pinned source blobs before executing.
const lib = path.join(path.resolve(process.argv[2]), 'river-review', 'src', 'lib');
const load = (name) => import(pathToFileURL(path.join(lib, name)).href);
const { buildPairedReplay } = await load('paired-replay.mjs');
const { canonicalJson } = await load('promotion-candidates.mjs');
const { computeTrustedKeyId, computeReplaySha256, buildReplayVerification } = await load('replay-verification.mjs');
const now = new Date('2027-01-02T00:00:00.000Z');
const run = (name) => ({ reviewRunId: name, caseId: 'DAT545-stage3-new-synthetic-rr', findings: [] });
const replay = buildPairedReplay({
  hypothesis: 'Synthetic receipt binding, not actual review evidence',
  baseline: { commitSha: 'a'.repeat(40), runs: [run('shadow-new-A')] },
  candidate: { commitSha: 'b'.repeat(40), runs: [run('shadow-new-B')] },
  verifier: { independent: true, verifierId: 'DAT545-shadow-fixture', runBy: 'synthetic' },
}, { now });

// Fixture-only ephemeral asymmetric keys: no real credentials or key files.
const a = generateKeyPairSync('ed25519');
const b = generateKeyPairSync('ed25519');
const trusted = a.publicKey.export({ type: 'spki', format: 'pem' });
const wrong = b.publicKey.export({ type: 'spki', format: 'pem' });
function makeAttestation(r, privateKey = a.privateKey, issuedAt = now.toISOString()) {
  const payload = {
    scope: 'paired-replay-verification',
    replaySha256: computeReplaySha256(r),
    manifestId: r.manifest.manifestId,
    experimentKey: r.manifest.experimentKey,
    manifestHash: r.manifest.manifestHash,
    candidateId: null,
    candidateContentHash: null,
    verifierId: r.manifest.verifier.verifierId,
    issuedAt,
  };
  return {
    schemaVersion: 1,
    kind: 'paired-replay-verifier-attestation',
    payload,
    signature: {
      algorithm: 'ed25519',
      keyId: computeTrustedKeyId(trusted).keyId,
      value: sign(null, Buffer.from(canonicalJson(payload), 'utf8'), privateKey).toString('base64'),
    },
  };
}
const attestation = makeAttestation(replay);
const check = (r, att, key = trusted) => buildReplayVerification({ replay: r, attestation: att, trustedPublicKeyPem: key, now });
const result = check(replay, attestation);
assert.equal(result.trust.signatureVerified, true);
assert.equal(result.trust.replayBindingVerified, true);
assert.equal(result.readOnly, true);
assert.equal(result.decision, null);
assert.equal(result.requiresHumanApproval, true);
assert.equal(result.autoPromotion, false);
assert.equal(result.autoCanary, false);
assert.deepEqual(result.writeEffects, []);

const changedReplay = structuredClone(replay);
changedReplay.untrustedExtra = 'new';
assert.throws(() => check(changedReplay, attestation), /does not bind/);
assert.throws(() => check(replay, attestation, wrong), /does not match/);
assert.throws(() => check(replay, makeAttestation(replay, b.privateKey)), /signature verification failed/);
const changedManifest = structuredClone(replay);
changedManifest.manifest.hypothesis = 'mutated';
assert.throws(() => check(changedManifest, attestation), /manifest verification failed/);

// Characterization, NOT a security guarantee. RR checks signature and binding,
// not freshness or consumption. No result is promoted to actual authorization.
const repeatedAccepted = check(replay, attestation).trust.signatureVerified;
const futureIssuedAccepted = check(replay, makeAttestation(replay, a.privateKey, '2037-01-01T00:00:00Z')).trust.signatureVerified;
assert.equal(repeatedAccepted, true);
assert.equal(futureIssuedAccepted, true);
console.log(JSON.stringify({
  replayDigest: computeReplaySha256(replay), valid: true, wrongKeyHold: true, wrongSignatureHold: true,
  changedReplayHold: true, changedManifestHold: true,
  repeatedAccepted, futureIssuedAccepted, readOnly: result.readOnly,
  decision: result.decision, requiresHumanApproval: result.requiresHumanApproval,
  autoPromotion: result.autoPromotion, autoCanary: result.autoCanary,
  writeEffects: result.writeEffects,
}));
