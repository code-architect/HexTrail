"""Review declared M01 flows against schemas, permissions and lifecycle edges."""

import ast
import copy
import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import OpenAPIV31SpecValidator
from referencing import Registry

from check_lifecycle import authorization_allowed, eligible, require, transition_allowed
from check_vectors import normalize


class ContractReview:
    """Check synthetic contract facts; do not perform application or provider I/O."""

    def __init__(self, specs: Path, api: dict[str, Any], registry: Registry) -> None:
        self.specs, self.api, self.registry = specs, api, registry
        self.fixtures = specs / "fixtures/v1"
        self.matrix = self.read(self.fixtures / "permissions.json")
        self.machines = self.read(self.fixtures / "transitions.json")["machines"]
        self.walkthroughs = self.read(self.fixtures / "walkthroughs.json")
        self.steps_checked = 0

    @staticmethod
    def read(path: Path) -> Any:
        """Read a UTF-8 fixture without depending on the Windows locale."""
        return json.loads(path.read_text(encoding="utf-8"))

    def validator(self, schema: dict[str, Any]) -> Draft202012Validator:
        """Build a schema validator resolving only the registered contract files."""
        return Draft202012Validator(schema, registry=self.registry, format_checker=FormatChecker())

    def validate_named(self, name: str, value: Any) -> bool:
        """Evaluate a value against the named versioned schema."""
        path = self.specs / "schemas/v1" / (name + ".json")
        return self.validator({"$ref": path.as_uri()}).is_valid(value)

    def allowed(self, operation: dict[str, Any], context: dict[str, Any] | None) -> bool:
        """Evaluate required permission conjunctions or explicit alternatives."""
        if not operation["security"]:
            return True
        if context is None:
            return False
        groups = operation.get("x-permission-alternatives", [operation["x-required-permissions"]])
        if groups == [[]]:
            require(operation["operationId"] == "post_logout", "Protected operation lacks a permission policy")
            return context["role"] in {"PLATFORM_ADMIN", "TENANT_ADMIN", "AUDITOR", "RECOVERY_OPERATOR"} and context["credential_state"] == "ACTIVE"
        require(all(groups), "Empty protected permission group")
        return any(all(authorization_allowed(self.matrix, dict(context, permission=p)) for p in group) for group in groups)

    def validate_content(self, declaration: dict[str, Any], media: str, value: Any) -> None:
        """Check a request/response using the actual OpenAPI media declaration."""
        require(media in declaration["content"], "Undeclared media type")
        schema = copy.deepcopy(declaration["content"][media]["schema"])
        if "$ref" in schema:
            schema["$ref"] = (self.specs / schema["$ref"]).resolve().as_uri()
        self.validator(schema).validate(value)

    def http_step(self, step: dict[str, Any], states: dict[str, str], flow: dict[str, Any]) -> None:
        """Review one declared HTTP exchange, including stable receipt behavior."""
        item = self.api["paths"][step["route"]]
        operation = item[step["method"]]
        authorized = self.allowed(operation, step["context"])
        require(authorized == step["expected_authorized"], "Route/role mismatch")
        require(authorized or step["status"] in {401, 403, 404}, "Denied operation claimed success")
        if step["status"] < 400:
            require(set(operation.get("x-required-guards", [])).issubset(step.get("satisfied_guards", [])), "Missing operation guard")
        if step["route"].endswith("/bootstrap-admin"):
            assigned = flow.get("initial_admin_assigned", False)
            if step["status"] == 201:
                require(not assigned and states["tenant"] == "PROVISIONING", "Bootstrap bypassed initial-only rule")
                flow["initial_admin_assigned"] = True
            elif step["status"] == 409:
                require(assigned, "Bootstrap conflict fixture has no initial assignment")
        for parameter in item.get("parameters", []):
            value = self.walkthroughs["path_parameters"][parameter["name"]]
            self.validator(parameter["schema"]).validate(value)
        if "requestBody" in operation:
            require("request" in step, "Required request body missing")
            self.validate_content(operation["requestBody"], "application/json", step["request"])
        if "delegation_scope" in operation.get("x-required-guards", []):
            body = step["request"]
            mutation_allowed = body["principal_id"] != step["context"]["principal_id"]
            if "permissions" in body:
                mutation_allowed = mutation_allowed and set(body["permissions"]).issubset(eligible(self.matrix, step["target_role"]))
            if step["status"] < 400:
                require(mutation_allowed, "Self-escalation or target role ceiling bypassed")
            elif step["status"] == 403:
                require(not authorized or not mutation_allowed, "Unexplained delegation denial")
        media = step.get("response_media", "application/problem+json" if step["status"] >= 400 else "application/json")
        response = operation["responses"][str(step["status"])]
        self.validate_content(response, media, step["response"])
        body = step["response"]
        if media == "application/problem+json":
            require(body["status"] == step["status"], "Problem status differs from HTTP")
        if step["route"] == "/v1/events" and step["method"] == "post" and authorized:
            normalized = normalize(json.dumps(step["request"]), "tenant-a", "payroll")
            if step["status"] == 202:
                require(body == flow["immutable_receipt"], "Immutable receipt changed")
                if "accepted_input" in flow:
                    require(normalized == normalize(json.dumps(flow["accepted_input"]), "tenant-a", "payroll"), "Accepted conflicting retry")
                else:
                    flow["accepted_input"] = step["request"]
            if step["status"] == 409:
                original = normalize(json.dumps(flow["accepted_input"]), "tenant-a", "payroll")
                key = ["tenant_id", "app_id", "event_id"]
                require(all(normalized[k] == original[k] for k in key) and normalized != original, "Conflict fixture is not a changed scoped retry")
        if isinstance(body, dict) and "event_archive" in body:
            require(body["event_archive"] == states["event_archive"], "Archive state differs")
        if isinstance(body, dict) and "local_evidence" in body:
            require(body["local_evidence"] == states["local_evidence"], "Local evidence state differs")
        if isinstance(body, dict) and "acceptance" in body and "event_archive" in body:
            for field in ["acceptance", "manifest_archive", "local_evidence"]:
                require(body[field] == states[field], "Status disagrees with lifecycle: " + field)
        if isinstance(body, dict) and "provider" in body:
            require(body["provider"]["state"] == states["provider"], "Provider state differs")
            require(body["provider"]["outcome"] == states["provider_outcome"], "Provider outcome differs")
            require(body["verification"]["state"] == states["verification"], "Verification state differs")
        if isinstance(body, dict) and "metadata" in body:
            require("payload" not in body["metadata"], "Payload in default metadata")
            if "event" in body:
                require(authorization_allowed(self.matrix, dict(step["context"], permission="payload:read")), "Ungranted payload projection")
        if step.get("assertion") == "held_replay_denied":
            require(states["scheduler"] == "HELD" and step["status"] == 409, "Held recovery replay bypassed")

    def transition_step(self, step: dict[str, Any], states: dict[str, str]) -> None:
        """Check the edge's current predecessor, guards and owning permission."""
        machine = self.machines[step["machine"]]
        edge = next(t for t in machine["transitions"] if t["id"] == step["edge"])
        proposed = dict(step, **{"from": states[step["machine"]], "to": edge["to"]})
        require(transition_allowed(machine, proposed) == step["expected"], "Illegal walkthrough edge: " + step["edge"])
        require(step["permission"] in eligible(self.matrix, step["owner"]), "Unauthorized transition owner")
        if step["expected"]:
            states[step["machine"]] = edge["to"]

    def steps(self, steps: list[dict[str, Any]], states: dict[str, str], flow: dict[str, Any]) -> None:
        """Walk declared state snapshots without invoking runtime use cases."""
        for step in steps:
            self.steps_checked += 1
            kind = step["kind"]
            if kind == "http":
                self.http_step(step, states, flow)
            elif kind == "transition":
                self.transition_step(step, states)
            elif kind == "branch":
                self.steps(step["steps"], copy.deepcopy(step["starting_states"]), copy.deepcopy(flow))
            elif kind == "recovery_gate":
                require(all(step["conditions"].values()) == step["expected"], "Unproven promotion gate")
                require(step["expected"] or step["result"] == "READ_ONLY_SIGNING_PAUSED", "Recovery must stay closed")
            else:
                raise ValueError("Unknown walkthrough step kind")

    def run(self) -> tuple[int, int, int, int]:
        """Check OpenAPI, regression cases, doc examples and all five flows."""
        OpenAPIV31SpecValidator(self.api, base_uri=(self.specs / "openapi.yaml").as_uri()).validate()
        cases = self.read(self.fixtures / "review-cases.json")
        for case in cases:
            require(self.validate_named(case["schema"], case["value"]) == case["valid"], case["id"])
        examples = 0
        for name in ["PLANS.md", "ARCHITECTURE.md"]:
            text = (self.specs.parent / name).read_text(encoding="utf-8")
            for block in re.findall(r"```json\s*\n(.*?)\n```", text, re.S):
                value = json.loads(block)
                schema = "event" if "schema_version" in value else "receipt" if "receipt_id" in value else "status"
                require(self.validate_named(schema, value), "Document example mismatch: " + name)
                examples += 1
        flows = self.walkthroughs["flows"]
        require([f["id"] for f in flows] == ["WF01", "WF02", "WF03", "WF04", "WF05"], "Missing required walkthrough")
        for flow in flows:
            self.steps(flow["steps"], copy.deepcopy(flow["starting_states"]), copy.deepcopy(flow))
        for case in self.walkthroughs["route_cases"]:
            operation = self.api["paths"][case["route"]][case["method"]]
            require(self.allowed(operation, case["context"]) == case["expected"], case["id"])
        self.coverage()
        return len(flows), self.steps_checked, len(cases), examples

    def coverage(self) -> None:
        """Bind all FR case groups and actual static callables to the plan."""
        coverage = self.read(self.specs / "coverage-map.json")
        require(coverage["scope"] == "SPECIFICATION_ONLY", "False runtime coverage")
        require(coverage["gates"] == ["V01", "V11", "V26"], "M01 gate drift")
        plan = (self.specs.parent / "PLANS.md").read_text(encoding="utf-8")
        expected = {}
        for line in plan.splitlines():
            if not line.startswith("| FR-"):
                continue
            parts = [value.strip() for value in line.split("|")]
            cases = set()
            for first, last in re.findall(r"\bV(\d{2})(?:[–-]V?(\d{2}))?", parts[5]):
                cases.update(f"V{i:02}" for i in range(int(first), int(last or first) + 1))
            expected[parts[1]] = (parts[2], cases)
        require(len(coverage["requirements"]) == len(expected) == 14, "Missing requirements")
        for row in coverage["requirements"]:
            priority, cases = expected.pop(row["id"])
            require(row["priority"] == priority and set(row["runtime_case_groups"]) == cases, row["id"])
            require(row["runtime_status"] == "NOT_IMPLEMENTED" and not row["runtime_test_names"], "Invented runtime tests")
        require(not expected, "Duplicate requirement rows")
        for check in coverage["implemented_checks"]:
            if "command" in check:
                require(check["command"] == "node scripts/generate_vectors.mjs --check", "Unknown reference command")
                continue
            file, symbol = check["entry_point"].split(":")
            tree = ast.parse((self.specs.parent / file).read_text(encoding="utf-8"))
            nodes = tree.body
            for name in symbol.split("."):
                node = next((n for n in nodes if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name), None)
                require(node is not None, "Nonexistent check: " + check["entry_point"])
                nodes = node.body
