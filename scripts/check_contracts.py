"""Check local contract schemas, references and declared fixture outcomes."""

import json
import re
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from check_lifecycle import check_lifecycle, require
from check_vectors import check_vectors
from check_review import ContractReview

ROOT = Path(__file__).resolve().parents[1]
SPECS = ROOT / "specs"


def read_json(path: Path) -> Any:
    """Read a UTF-8 JSON contract or fixture."""
    return json.loads(path.read_text(encoding="utf-8"))


def check_references(value: Any, base: Path) -> None:
    """Resolve each local reference and JSON pointer without network access."""
    if isinstance(value, dict):
        if "$ref" in value:
            location, _, fragment = value["$ref"].partition("#")
            if ":" in location:
                raise ValueError("Contract references must be local.")
            target = (base.parent / location).resolve() if location else base
            target.relative_to(SPECS.resolve())
            content = yaml.safe_load(target.read_text(encoding="utf-8"))
            if fragment:
                for part in fragment.lstrip("/").split("/"):
                    content = content[part.replace("~1", "/").replace("~0", "~")]
        for child in value.values():
            check_references(child, base)
    elif isinstance(value, list):
        for child in value:
            check_references(child, base)


def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate keys in the parser fixture."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def main() -> None:
    """Validate contracts and print counts; raise on any mismatch."""
    schema_paths = list((SPECS / "schemas/v1").glob("*.json"))
    documents = {path: read_json(path) for path in schema_paths}
    registry = Registry().with_resources(
        (path.as_uri(), Resource.from_contents(doc))
        for path, doc in documents.items()
    )
    for path, doc in documents.items():
        Draft202012Validator.check_schema(doc)
        check_references(doc, path)
    api_path = SPECS / "openapi.yaml"
    api = yaml.safe_load(api_path.read_text(encoding="utf-8"))
    check_references(api, api_path)
    operation_ids: set[str] = set()
    for route, item in api["paths"].items():
        parameters = item.get("parameters", [])
        declared = {p["name"] for p in parameters if p["in"] == "path" and p["required"]}
        require(declared == set(re.findall(r"\{(.*?)\}", route)), "Path parameters: " + route)
        for method, operation in item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            identifier = operation["operationId"]
            require(identifier not in operation_ids, "Duplicate operation: " + identifier)
            operation_ids.add(identifier)
            require("security" in operation and bool(operation["responses"]), identifier)
    cases = read_json(SPECS / "fixtures/v1/cases.json")
    for case in cases:
        path = SPECS / "fixtures/v1" / case["file"]
        if case.get("parser_valid") is False:
            try:
                json.loads(path.read_text(), object_pairs_hook=reject_duplicate_keys)
            except ValueError:
                continue
            raise AssertionError(f"Parser unexpectedly accepted {case['file']}")
        schema_path = SPECS / "schemas/v1" / (case["schema"] + ".json")
        validator = Draft202012Validator(
            {"$ref": schema_path.as_uri()}, registry=registry,
            format_checker=FormatChecker(),
        )
        require(validator.is_valid(read_json(path)) == case["schema_valid"], case["file"])
    roles, machines, auth_cases, transition_cases = check_lifecycle(SPECS, api)
    canonical_cases, tree_cases, rejected_cases = check_vectors()
    flows, flow_steps, review_cases, doc_examples = ContractReview(SPECS, api, registry).run()
    print(f"PASS: {len(documents)} schemas, {len(operation_ids)} operations, {len(cases)} fixtures; {roles} roles, {machines} state machines, {auth_cases} authorization cases, {transition_cases} transition cases; runtime authorization/persistence/destination checks not run.")
    print(f"PASS: independent Python vector check: {canonical_cases} canonical cases, {tree_cases} tree/batch cases, {rejected_cases} rejected inputs/proofs; live provider verification not run.")
    print(f"PASS: OpenAPI 3.1; {flows} declared flows / {flow_steps} steps; {review_cases} contract regressions; {doc_examples} documentation examples. No application or recovery drill executed.")


if __name__ == "__main__":
    main()
