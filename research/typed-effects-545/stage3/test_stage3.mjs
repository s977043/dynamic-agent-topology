import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { runCases, concurrentReplay } from './fixtures.mjs';

const cases = JSON.parse(readFileSync(new URL('./cases.json', import.meta.url), 'utf8'));
test('frozen 40 cases: exact verdict and reason, no authority or skip', () => {
  const rows = runCases(cases);
  assert.equal(rows.length, 40);
  assert.equal(new Set(rows.map(r => r.id)).size, 40);
  for (const r of rows) {
    assert.equal(r.actual,r.expected,r.id);
    assert.equal(r.reason,r.expectedReason,r.id);
    assert.equal(r.mayExecute,false,r.id);
    assert.equal(r.maySkip,false,r.id);
  }
});
test('two concurrent verifiers sharing one isolated ledger consume at most once', async () => {
  const d=mkdtempSync(join(tmpdir(),'dat545-race-'));
  try {
    const r=await concurrentReplay(join(d,'ledger.sqlite'));
    assert.deepEqual(r,['CONSISTENT','HOLD']);
  } finally { rmSync(d,{recursive:true,force:true}); }
});
