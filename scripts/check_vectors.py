"""Independently check frozen v1 fixtures; this is specification tooling only."""

import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "specs/fixtures/v1/vectors"


def require(condition: bool, reason: str) -> None:
    """Reject a mismatched vector without exposing input bytes."""
    if not condition:
        raise ValueError(reason)


def digest(*values: bytes) -> bytes:
    """Use the standard SHA-256 implementation on concatenated raw bytes."""
    return hashlib.sha256(b"".join(values)).digest()


def reject_number(_: str) -> None:
    """Reject floating-point and nonfinite tokens before canonicalization."""
    raise ValueError("Unsupported number token")


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate object keys at every depth."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        require(key not in result, "Duplicate property")
        result[key] = value
    return result


def normalize(raw: str, tenant: str, app: str) -> dict[str, Any]:
    """Validate the fixture envelope and normalize its trusted scope and time."""
    event = json.loads(raw, parse_float=reject_number, parse_constant=reject_number,
                       object_pairs_hook=unique_object)
    schema = json.loads((ROOT / "specs/schemas/v1/event.json").read_text())
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(event)
    require(event.get("tenant_id", tenant) == tenant and event["app_id"] == app, "Scope mismatch")
    timestamp = event["occurred_at"]
    require(bool(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)", timestamp)), "Timestamp precision/offset")
    instant = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(timezone.utc)
    event["occurred_at"] = instant.isoformat(timespec="microseconds").replace("+00:00", "Z")
    event["tenant_id"] = tenant
    rfc8785.dumps(event)  # Reject unsafe integers and invalid Unicode, including keys.
    return event


def scope_digest(context: dict[str, Any]) -> bytes:
    """Compute the partition domain from the exact ordered context tuple."""
    return digest(rfc8785.dumps([context[name] for name in
        ["installation_id", "tenant_id", "app_id", "scheme_version", "partition_id"]]))


def merkle_root(leaves: list[bytes]) -> bytes:
    """Recompute a nonempty tree, promoting unpaired nodes unchanged."""
    require(bool(leaves), "Empty batch")
    level = leaves[:]
    while len(level) > 1:
        level = [digest(b"\x02", level[i], level[i + 1]) if i + 1 < len(level)
                 else level[i] for i in range(0, len(level), 2)]
    return level[0]


def check_path(leaf: bytes, proof: dict[str, Any], root: bytes, trusted_count: int) -> None:
    """Check sibling side/level and complete path against manifest-bound size."""
    index, size = proof["leaf_index"], proof["tree_size"]
    require(size == trusted_count and 0 <= index < size, "Proof position/size")
    steps = iter(proof["siblings"])
    level, value = 0, leaf
    while size > 1:
        sibling_index = index ^ 1
        if sibling_index < size:
            step = next(steps, None)
            require(step is not None, "Missing sibling")
            side = "LEFT" if sibling_index < index else "RIGHT"
            require(step["side"] == side and step["level"] == level, "Sibling side/level")
            sibling = bytes.fromhex(step["digest"])
            require(len(sibling) == 32, "Sibling width")
            value = digest(b"\x02", sibling, value) if side == "LEFT" else digest(b"\x02", value, sibling)
        index, size, level = index // 2, (size + 1) // 2, level + 1
    require(next(steps, None) is None and value == root, "Extra sibling or root mismatch")


def check_tree(vector: dict[str, Any]) -> None:
    """Check contiguous range and every inclusion path using frozen trusted data."""
    context, previous = vector["context"], bytes.fromhex(vector["previous_head"])
    scope = scope_digest(context)
    require(scope.hex() == vector["scope_digest"], "Scope digest")
    leaves = []
    for offset, member in enumerate(vector["members"]):
        sequence = vector["start_sequence"] + offset
        require(member["sequence"] == sequence, "Missing/reordered sequence")
        envelope = member["envelope"]
        require(envelope["tenant_id"] == context["tenant_id"] and envelope["app_id"] == context["app_id"], "Member scope")
        content = digest(rfc8785.dumps(envelope))
        head = digest(b"\x01", scope, sequence.to_bytes(8, "big"), previous, content)
        leaf = digest(b"\x00", head)
        require(content.hex() == member["content_digest"], "Content changed")
        require(head.hex() == member["chain_head"] and leaf.hex() == member["leaf"], "Chain changed")
        previous = head
        leaves.append(leaf)
    root = bytes.fromhex(vector["root"])
    require(merkle_root(leaves) == root, "Tree root changed")
    require(len(vector["proofs"]) == len(leaves), "Missing member proof")
    for index, proof in enumerate(vector["proofs"]):
        require(proof["leaf_index"] == index, "Proof member order")
        check_path(leaves[index], proof, root, len(leaves))


def tamper(vector: dict[str, Any], mutation: str) -> dict[str, Any]:
    """Apply one specified negative-fixture change to a fresh copy."""
    changed = copy.deepcopy(vector)
    member, proof = changed["members"][0], changed["proofs"][0]
    step = proof["siblings"][0]
    if mutation == "content":
        member["envelope"]["payload"]["enabled"] = False
    elif mutation == "scope":
        changed["context"]["tenant_id"] = "tenant-b"
    elif mutation == "sequence":
        member["sequence"] += 1
    elif mutation == "predecessor":
        changed["previous_head"] = "ff" * 32
    elif mutation == "missing_member":
        changed["members"].pop(1)
    elif mutation == "reordered_members":
        changed["members"].reverse()
    elif mutation == "side":
        step["side"] = "LEFT" if step["side"] == "RIGHT" else "RIGHT"
    elif mutation == "sibling":
        step["digest"] = "ff" * 32
    elif mutation == "level":
        step["level"] += 1
    elif mutation == "missing_sibling":
        proof["siblings"].pop()
    elif mutation == "extra_sibling":
        proof["siblings"].append(copy.deepcopy(step))
    elif mutation == "leaf_index":
        proof["leaf_index"] = 1
    elif mutation == "tree_size":
        proof["tree_size"] += 1
    elif mutation == "root":
        changed["root"] = "ff" * 32
    else:
        raise ValueError("Unknown negative fixture")
    return changed


def check_vectors() -> tuple[int, int, int]:
    """Check canonical bytes, fixed digests, trees, batch continuity and failures."""
    vectors = json.loads((DIRECTORY / "vectors.json").read_text(encoding="utf-8"))
    require(vectors["version"] == vectors["canonicalization_version"] == vectors["proof_version"] == 1, "Unsupported fixture version")
    encoded_cases = {}
    for case in vectors["canonical_cases"]:
        event = normalize(json.dumps(case["input"]), case["trusted_tenant"], case["trusted_app"])
        encoded = rfc8785.dumps(event)
        require(encoded == case["expected_utf8"].encode("utf-8"), case["id"])
        require(len(encoded) == case["expected_length"] and digest(encoded).hex() == case["expected_digest"], case["id"])
        if case["same_as"]:
            require(encoded == encoded_cases[case["same_as"]], "Equivalent event differs")
        encoded_cases[case["id"]] = encoded
    reference = encoded_cases["reference"]
    require(reference == (DIRECTORY / "reference.canonical.json").read_bytes(), "Canonical file bytes")
    require(len(reference) == 257 and digest(reference).hex() == "dd6993f7dec3bcffec4657128eac708bf0dbccea3a28e2e47323662f9502c6cd", "Plan reference digest")
    require(encoded_cases["unicode_composed"] != encoded_cases["unicode_decomposed"], "Unicode normalized unexpectedly")
    for name in ["altered_payload", "altered_action"]:
        require(digest(encoded_cases[name]) != digest(reference), "Altered canonical content")
    rejected = 0
    for case in vectors["rejected_inputs"]:
        try:
            normalize(case["raw_json"], "tenant-a", "payroll")
        except (ValueError, ValidationError):
            rejected += 1
        else:
            raise ValueError("Invalid input accepted: " + case["id"])
    trees = {vector["id"]: vector for vector in vectors["tree_cases"]}
    for vector in trees.values():
        check_tree(vector)
        if "previous_batch" in vector:
            previous = trees[vector["previous_batch"]]
            require(vector["previous_head"] == previous["members"][-1]["chain_head"], "Batch predecessor")
            require(vector["start_sequence"] == previous["members"][-1]["sequence"] + 1, "Batch sequence")
            require(vector["context"] == previous["context"], "Batch scope")
    joined = trees["batch_1"]["members"] + trees["batch_2"]["members"]
    require(joined == trees["size_8"]["members"], "Cross-batch chain continuity")
    manifest = json.loads((DIRECTORY / "manifest-five.json").read_text())
    proof = json.loads((DIRECTORY / "proof-odd-last.json").read_text())
    require(digest(rfc8785.dumps(manifest)).hex() == vectors["manifest_digest"], "Manifest digest")
    require(proof["manifest"] == manifest and manifest["count"] == 5, "Proof manifest")
    five = trees["size_5"]
    require(manifest["root"] == five["root"] and manifest["terminal_head"] == five["members"][-1]["chain_head"], "Manifest commitment")
    require(manifest["start_sequence"] == 1 and manifest["end_sequence"] == 5, "Manifest range")
    for actual, expected in zip(manifest["members"], five["members"], strict=True):
        require(actual["sequence"] == expected["sequence"] and actual["content_digest"] == expected["content_digest"] and actual["chain_head"] == expected["chain_head"], "Manifest member")
    require(proof["event_ref"] == manifest["members"][proof["leaf_index"]]["event_ref"], "Proof reference")
    check_path(bytes.fromhex(five["members"][4]["leaf"]), proof, bytes.fromhex(manifest["root"]), manifest["count"])
    first = trees["size_1"]
    require(first["scope_digest"] == "abc7ee15a7e72644321a4549562d9a14f4d4e59b8ee8a08cd5c32c1bb3f39356", "Plan scope vector")
    require(first["members"][0]["chain_head"] == "cbfe269a45e10cb10986ee022cb97784f12c5d1c2b7563ea9b9f527ee5535b9b", "Plan chain vector")
    require(first["root"] == "bdcef96d1df2b6b76a82ea59d6eb341d7425af97a8014b3aa13082172188bd80", "Plan leaf vector")
    for case in vectors["negative_cases"]:
        require(case["expected"] is False, "Negative fixture outcome")
        try:
            check_tree(tamper(trees[case["vector"]], case["mutation"]))
        except ValueError:
            rejected += 1
        else:
            raise ValueError("Altered evidence accepted: " + case["id"])
    try:
        merkle_root([])
    except ValueError:
        rejected += 1
    else:
        raise ValueError("Empty batch accepted")
    return len(encoded_cases), len(trees), rejected


if __name__ == "__main__":
    print("PASS: canonical cases / tree cases / rejected cases:", check_vectors())
