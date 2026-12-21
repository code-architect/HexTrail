# Proof v1 — frozen local reference

This freezes the PLANS.md 4.6 / D04 construction with no protocol change.
Use established SHA-256 implementations; all concatenations below operate on
raw bytes. Hex strings in fixtures represent 32-byte values. `J` is the exact
RFC 8785 UTF-8 representation under the canonicalization v1 profile, `H` is
SHA-256, and `u64` is unsigned eight-byte big-endian encoding.

```text
D_i    = H(J(trusted normalized envelope))
S      = H(J([installation_id, tenant_id, app_id, scheme_version, partition_id]))
C_0    = 32 zero bytes for a new partition
C_i    = H(0x01 || S || u64(i) || C_(i-1) || D_i)
leaf_i = H(0x00 || C_i)
parent = H(0x02 || left || right)
```

Each prefix denotes one byte. Sequence starts at 1 and is contiguous within
the partition. The local scheme is 1 and partition is 0. Batch boundaries do
not reset the chain. Start each later batch at the previous batch's next
sequence and previous terminal head, with unchanged scope.

Leaves are ordered by sequence. Empty trees are forbidden; one leaf is its
root. Promote an unpaired node unchanged at every level rather than duplicating
it. For each sibling preserve `side`, zero-based `level`, and its raw digest;
the proof also preserves `leaf_index` and `tree_size`. An absent sibling during
promotion has no path entry. Reject missing or extra entries, unexpected
side/level, out-of-bounds index and a size inconsistent with trusted manifest
membership. The size assertion comes from the immutable manifest; a path alone
cannot establish the contents of unvisited subtrees.

`schemas/v1/manifest.json` freezes scoped ordered membership, sequence range,
previous and terminal heads, versions, count, key and root. Its digest is
SHA-256 over its canonical JSON bytes. Provider observations and retry times
remain outside it. The opaque 32-byte batch key is generated once and persisted
before any external effect. The fixture's `11`-filled key is synthetic, not a
runtime key generation rule. `schemas/v1/proof.json` binds an event reference
and its path to this manifest. All JSON values must be serializable without
loss under the selected canonicalization profile.

## Reference and rejection cases

The first event produces the plan's fixed reference values:

| Value | Hex |
|---|---|
| S | `abc7ee15a7e72644321a4549562d9a14f4d4e59b8ee8a08cd5c32c1bb3f39356` |
| C_1 | `cbfe269a45e10cb10986ee022cb97784f12c5d1c2b7563ea9b9f527ee5535b9b` |
| leaf_1/root | `bdcef96d1df2b6b76a82ea59d6eb341d7425af97a8014b3aa13082172188bd80` |

`fixtures/v1/vectors/vectors.json` freezes complete ordered members, heads,
leaves, roots and every inclusion path for 1, 2, 3, 5 and 8 events. Two further
cases split the same eight-event chain into batches of three and five. Their
joined chain must match the uninterrupted eight-event chain; their Merkle
roots each commit only their own batch membership.

`manifest-five.json` is a schema-valid frozen manifest with its canonical
digest recorded in `vectors.json`. `proof-odd-last.json` proves the final leaf
of that five-event batch and exercises promotion across two levels. The
earlier `manifest-structural.json` and `proof-structural.json` remain explicitly
structural examples and are not cryptographically verified evidence.

Independent Python checks recompute the chain, roots, paths and manifest
digest from the Node-generated fixtures. Negative cases alter content, scope,
sequence, preceding head, member ordering/count, path side/digest/level,
index/size, root and batch join; each must fail. Empty batches must also fail.

These checks verify functional consistency with the selected construction.
Live verification still needs network identity, canonical receipts, finality,
signer authorization and provider availability. Inclusion does not establish
complete capture of producer activity or truth of producer assertions. A full
continuity claim requires all links or a trusted checkpoint and intervening
range. Missing payload bytes preclude a successful full-content verification.
