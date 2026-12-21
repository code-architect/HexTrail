// Independent fixture producer for the restricted v1 profile, not runtime code.
// Canonical primitive serialization and UTF-16 key sorting follow RFC 8785.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const directory = root + 'specs/fixtures/v1/vectors/';
mkdirSync(directory, { recursive: true });
const digest = (...parts) => createHash('sha256').update(Buffer.concat(parts)).digest();
const bytes = value => Buffer.from(value, 'hex');
const canonical = value => {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value !== null && typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
  }
  return JSON.stringify(value);
};
const hashJson = value => digest(Buffer.from(canonical(value)));
const sequenceBytes = sequence => {
  const buffer = Buffer.alloc(8);
  buffer.writeBigUInt64BE(BigInt(sequence));
  return buffer;
};
const source = JSON.parse(readFileSync(root + 'specs/fixtures/v1/event-valid.json', 'utf8'));
const base = { ...source, tenant_id: 'tenant-a', occurred_at: '2026-12-20T00:00:00.000000Z' };
const context = { installation_id: 'inst-demo', tenant_id: 'tenant-a', app_id: 'payroll', scheme_version: 1, partition_id: 0 };
const canonicalCases = [];
function addCanonical(id, input, normalized, sameAs = null) {
  const encoded = canonical(normalized);
  canonicalCases.push({ id, input, trusted_tenant: 'tenant-a', trusted_app: 'payroll', expected_utf8: encoded, expected_length: Buffer.byteLength(encoded), expected_digest: hashJson(normalized).toString('hex'), same_as: sameAs });
}
addCanonical('reference', source, base);
const reordered = Object.fromEntries(Object.entries(source).reverse());
reordered.actor = { id: 'user-7', type: 'user' };
addCanonical('reordered', reordered, base, 'reference');
addCanonical('offset_positive', { ...source, occurred_at: '2026-12-20T05:30:00+05:30' }, base, 'reference');
addCanonical('offset_negative', { ...source, occurred_at: '2026-12-19T16:00:00-08:00' }, base, 'reference');
for (const [id, payload] of [
  ['unicode_sort', { '\ue000': 1, '😀': 2, 'é': 'é', 'e\u0301': 'e\u0301', '2': 2, '10': 10 }],
  ['unicode_composed', { text: 'é' }],
  ['unicode_decomposed', { text: 'e\u0301' }],
  ['safe_integer_bounds', { min: -9007199254740991, max: 9007199254740991, zero: 0 }],
  ['escaping', { text: 'quote" slash/ backslash\\ \b\t\n\f\r\u0000\u001f', nested: [null, true, false, { z: '😀' }] }],
  ['altered_payload', { enabled: false }],
]) addCanonical(id, { ...source, payload }, { ...base, payload });
addCanonical('altered_action', { ...source, action: 'role.created' }, { ...base, action: 'role.created' });
addCanonical('fractional_time', { ...source, occurred_at: '2026-12-20T00:00:00.1234Z' }, { ...base, occurred_at: '2026-12-20T00:00:00.123400Z' });

function tree(id, count, start = 1, predecessor = '00'.repeat(32)) {
  const scope = hashJson([context.installation_id, context.tenant_id, context.app_id, 1, 0]);
  let previous = bytes(predecessor);
  const members = [];
  for (let offset = 0; offset < count; offset++) {
    const sequence = start + offset;
    const envelope = { ...base, event_id: sequence === 1 ? 'evt-042' : `evt-vector-${sequence}` };
    const content = hashJson(envelope);
    const head = digest(Buffer.from([1]), scope, sequenceBytes(sequence), previous, content);
    const leaf = digest(Buffer.from([0]), head);
    members.push({ sequence, envelope, content_digest: content.toString('hex'), chain_head: head.toString('hex'), leaf: leaf.toString('hex') });
    previous = head;
  }
  const levels = [members.map(member => bytes(member.leaf))];
  while (levels.at(-1).length > 1) {
    const current = levels.at(-1), next = [];
    for (let i = 0; i < current.length; i += 2) next.push(i + 1 === current.length ? current[i] : digest(Buffer.from([2]), current[i], current[i + 1]));
    levels.push(next);
  }
  const proofs = members.map((_, leaf_index) => {
    const siblings = [];
    let index = leaf_index;
    for (let level = 0; level < levels.length - 1; level++) {
      const sibling = index ^ 1;
      if (sibling < levels[level].length) siblings.push({ side: sibling < index ? 'LEFT' : 'RIGHT', level, digest: levels[level][sibling].toString('hex') });
      index = Math.floor(index / 2);
    }
    return { leaf_index, tree_size: count, siblings };
  });
  return { id, context, start_sequence: start, previous_head: predecessor, scope_digest: scope.toString('hex'), members, root: levels.at(-1)[0].toString('hex'), proofs };
}
const trees = [1, 2, 3, 5, 8].map(count => tree(`size_${count}`, count));
const first = tree('batch_1', 3);
const second = tree('batch_2', 5, 4, first.members.at(-1).chain_head);
second.previous_batch = 'batch_1';
trees.push(first, second);
const five = trees.find(value => value.id === 'size_5');
const manifest = {
  version: 1, ...context, algorithm: 'SHA-256', batch_key: '11'.repeat(32),
  start_sequence: 1, end_sequence: 5, previous_head: five.previous_head,
  terminal_head: five.members.at(-1).chain_head, count: 5,
  members: five.members.map(member => ({ event_ref: `e_vector_${member.sequence}`, sequence: member.sequence, content_digest: member.content_digest, chain_head: member.chain_head })),
  root: five.root,
};
const inclusion = { version: 1, event_ref: 'e_vector_5', manifest, ...five.proofs[4] };
const negative = [
  ['changed_content', 'content'], ['wrong_scope', 'scope'], ['wrong_sequence', 'sequence'],
  ['wrong_predecessor', 'predecessor'], ['missing_member', 'missing_member'], ['reordered_members', 'reordered_members'],
  ['wrong_side', 'side'], ['wrong_sibling', 'sibling'], ['wrong_level', 'level'],
  ['missing_sibling', 'missing_sibling'], ['extra_sibling', 'extra_sibling'],
  ['wrong_leaf_index', 'leaf_index'], ['wrong_tree_size', 'tree_size'], ['wrong_root', 'root'],
].map(([id, mutation]) => ({ id, vector: 'size_5', mutation, expected: false }));
negative.push({ id: 'broken_batch_join', vector: 'batch_2', mutation: 'predecessor', expected: false });
const rejected = [];
for (const [id, value] of [
  ['float', '{"amount":1.0}'], ['nonfinite', '{"amount":NaN}'], ['unsafe_integer', '{"amount":9007199254740992}'],
  ['duplicate_key', '{"x":1,"x":2}'], ['lone_surrogate', '{"text":"\\ud800"}'],
]) rejected.push({ id, raw_json: JSON.stringify(source).replace('{"enabled":true}', value) });
for (const [id, changes] of [
  ['naive_time', { occurred_at: '2026-12-20T00:00:00' }],
  ['fine_precision', { occurred_at: '2026-12-20T00:00:00.1234567Z' }],
  ['invalid_date', { occurred_at: '2026-02-30T00:00:00Z' }],
  ['scope_mismatch', { tenant_id: 'tenant-b' }],
  ['app_mismatch', { app_id: 'finance' }],
  ['incompatible_version', { schema_version: 2 }],
]) rejected.push({ id, raw_json: JSON.stringify({ ...source, ...changes }) });
const result = { version: 1, canonicalization_version: 1, proof_version: 1, producer: { runtime: process.version, implementation: 'Node crypto SHA-256; ECMAScript primitive serialization and explicit UTF-16 property sorting', source: 'scripts/generate_vectors.mjs', reference: 'https://www.rfc-editor.org/rfc/rfc8785' }, canonical_cases: canonicalCases, rejected_inputs: rejected, tree_cases: trees, negative_cases: negative, manifest_digest: hashJson(manifest).toString('hex') };
const encode = value => JSON.stringify(value, null, 2) + '\n';
const files = { 'reference.canonical.json': canonical(base), 'manifest-five.json': encode(manifest), 'proof-odd-last.json': encode(inclusion) };
if (process.argv.includes('--check')) {
  const saved = JSON.parse(readFileSync(directory + 'vectors.json', 'utf8'));
  result.producer.runtime = saved.producer.runtime; // Compare content across runtime upgrades.
  if (encode(saved) !== encode(result)) throw new Error('Frozen vectors differ; review the format/version before regeneration.');
  for (const [name, contents] of Object.entries(files)) {
    if (readFileSync(directory + name, 'utf8') !== contents) throw new Error('Frozen file differs: ' + name);
  }
  console.log('PASS: independent Node reference matches frozen vectors');
} else {
  if (!process.argv.includes('--write')) throw new Error('Use --check or explicitly --write');
  writeFileSync(directory + 'vectors.json', encode(result));
  for (const [name, contents] of Object.entries(files)) writeFileSync(directory + name, contents);
  console.log('Wrote frozen vectors; verify independently before accepting');
}
