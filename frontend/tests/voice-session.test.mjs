import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createVoiceSession } from '../src/voice-session.ts';

function deferred() { let resolve; const promise = new Promise(r => { resolve = r; }); return { promise, resolve }; }

test('previews retain the initialization header and grow without duplicating text', async () => {
  const snapshots = [], displayed = [];
  const session = createVoiceSession('audio/webm', async blob => { snapshots.push(await blob.text()); return snapshots.length === 1 ? 'Hola' : 'Hola Sentinel'; }, text => displayed.push(text), () => assert.fail('Unexpected failure'));
  session.append(new Blob(['WEBM_HEADER|part1'])); await session.preview();
  session.append(new Blob(['|part2'])); await session.preview();
  assert.deepEqual(snapshots, ['WEBM_HEADER|part1', 'WEBM_HEADER|part1|part2']);
  assert.deepEqual(displayed, ['Hola', 'Hola Sentinel']);
});

test('only one preview is in flight and unchanged audio is not retranscribed', async () => {
  const pending = deferred(); let calls = 0;
  const session = createVoiceSession('audio/webm', () => { calls++; return pending.promise; }, () => {}, () => {});
  session.append(new Blob(['header'])); const first = session.preview();
  await session.preview(); assert.equal(calls, 1);
  pending.resolve('Hola'); await first; await session.preview(); assert.equal(calls, 1);
});

test('cancel aborts a preview and prevents late text from changing the draft', async () => {
  const pending = deferred(); let signal; let updates = 0;
  const session = createVoiceSession('audio/webm', (_, s) => { signal = s; return pending.promise; }, () => updates++, () => assert.fail('Abort is not an error'));
  session.append(new Blob(['header'])); const preview = session.preview(); session.cancel();
  assert.equal(signal.aborted, true); pending.resolve('Stale text'); await preview;
  await session.preview(); assert.equal(updates, 0);
});

test('the complete final transcription takes precedence over an older preview', async () => {
  const pending = deferred(); let firstSignal; let calls = 0; const displayed = [];
  const session = createVoiceSession('audio/webm', (_, signal) => { calls++; if (calls === 1) { firstSignal = signal; return pending.promise; } return Promise.resolve('Texto completo'); }, text => displayed.push(text), () => {});
  session.append(new Blob(['header'])); const preview = session.preview();
  session.append(new Blob(['last fragment'])); const finalText = await session.finish();
  assert.equal(firstSignal.aborted, true); assert.equal(finalText, 'Texto completo');
  pending.resolve('Texto antiguo'); await preview; assert.deepEqual(displayed, []);
});

test('cancel also aborts the final transcription', async () => {
  const pending = deferred(); let signal;
  const session = createVoiceSession('audio/webm', (_, s) => { signal = s; return pending.promise; }, () => {}, () => {});
  session.append(new Blob(['header'])); const finishing = session.finish(); session.cancel();
  assert.equal(signal.aborted, true); pending.resolve('Do not show');
  await assert.rejects(finishing, { name: 'AbortError' });
});

test('preview failure does not prevent a final transcription', async () => {
  let calls = 0; let notices = 0;
  const session = createVoiceSession('audio/webm', async () => { if (++calls === 1) throw new Error('Preview unavailable'); return 'Resultado final'; }, () => {}, () => notices++);
  session.append(new Blob(['header'])); await session.preview();
  assert.equal(notices, 1); assert.equal(await session.finish(), 'Resultado final');
});

test('a quota error stops preview retries while allowing the final attempt', async () => {
  let calls = 0;
  const session = createVoiceSession('audio/webm', async () => { if (++calls === 1) throw Object.assign(new Error('Quota'), { status: 429 }); return 'Final'; }, () => {}, () => {});
  session.append(new Blob(['header'])); await session.preview();
  session.append(new Blob(['next'])); await session.preview(); assert.equal(calls, 1);
  assert.equal(await session.finish(), 'Final'); assert.equal(calls, 2);
});

test('empty audio is not submitted', async () => {
  const session = createVoiceSession('audio/webm', () => assert.fail('Empty upload'), () => {}, () => {});
  await session.preview(); await assert.rejects(session.finish(), /Empty audio/);
});
