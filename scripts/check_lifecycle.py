"""Check declarative role and lifecycle fixtures, without running application code."""

import json
from pathlib import Path
from typing import Any


def require(condition: bool, message: str) -> None:
    """Fail a contract check even when Python assertions are disabled."""
    if not condition:
        raise ValueError(message)


def eligible(matrix: dict[str, Any], role: str) -> set[str]:
    """Return the role's eligibility ceiling, not effective current grants."""
    row = matrix["roles"].get(role, {})
    return set(row.get("default_permissions", []) + row.get("additional_permissions", []))


def authorization_allowed(matrix: dict[str, Any], case: dict[str, Any]) -> bool:
    """Evaluate synthetic context facts against the declared permission matrix."""
    role, permission = case["role"], case["permission"]
    if permission not in eligible(matrix, role) or permission not in case["grants"]:
        return False
    if case["credential_state"] != "ACTIVE":
        return False
    if not case["membership_current"] or not case["authorization_version_current"]:
        return False
    if not case["installation_id"] or case["installation_id"] != case["target_installation"]:
        return False
    if matrix["permissions"][permission]["scope"] == "INSTALLATION":
        return True
    if not case["tenant_id"] or case["tenant_id"] != case["target_tenant"]:
        return False
    scope = matrix["permissions"][permission]["scope"]
    if scope == "TENANT_APP" and (not case["app_id"] or case["app_id"] != case["target_app"]):
        return False
    if role == "POLICY_WORKER":
        return False  # Expiration is deliberately disabled in the local profile.
    if role in {"RUNTIME_WORKER", "RUNTIME_RELAY", "RUNTIME_SCHEDULER"}:
        if not case["committed_job"] or case["held"]:
            return False
        if role == "RUNTIME_WORKER":
            if not case["assigned_stage"] or case["assigned_stage"] != case["job_stage"]:
                return False
            if permission.startswith("stage:"):
                return permission.removeprefix("stage:").upper() == case["job_stage"]
        return True
    if case["tenant_state"] == "SUSPENDED" and role == "RECOVERY_OPERATOR":
        return True
    if role == "TENANT_ADMIN" and permission == "tenant:admin":
        return case["tenant_state"] in {"PROVISIONING", "ACTIVE"}
    if scope == "TENANT_APP" and case["app_state"] != "ACTIVE":
        return role == "RECOVERY_OPERATOR" and case["tenant_state"] == "ACTIVE"
    return case["tenant_state"] == "ACTIVE"


def transition_allowed(machine: dict[str, Any], case: dict[str, Any]) -> bool:
    """Check a proposed edge and its explicitly supplied trusted guard facts."""
    return any(
        case["from"] in edge["from"] and case["to"] == edge["to"]
        and case["owner"] == edge["owner"]
        and case["permission"] == edge["permission"]
        and set(edge["guards"]).issubset(case["satisfied_guards"])
        for edge in machine["transitions"]
    )


def check_lifecycle(specs: Path, api: dict[str, Any]) -> tuple[int, int, int, int]:
    """Check reference integrity, API coverage, graph invariants and negative cases."""
    fixture_dir = specs / "fixtures/v1"

    def load(name: str) -> Any:
        return json.loads((fixture_dir / name).read_text(encoding="utf-8"))

    matrix, lifecycle = load("permissions.json"), load("transitions.json")
    require(matrix["version"] == lifecycle["version"] == 1, "Unsupported fixture version")
    require(matrix["default"] == "DENY", "Default must deny")
    for role in matrix["roles"]:
        require(eligible(matrix, role).issubset(matrix["permissions"]), f"Unknown permission: {role}")
    for item in api["paths"].values():
        for method, operation in item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            require(set(operation.get("x-required-guards", [])).issubset(lifecycle["guards"]), "Unknown API guard")
            alternatives = operation.get("x-permission-alternatives", [])
            require(not (alternatives and operation["x-required-permissions"]), "Ambiguous permission expression")
            permissions = set(operation["x-required-permissions"])
            for group in alternatives:
                require(bool(group), "Empty permission alternative")
                permissions.update(group)
            for permission in permissions:
                require(permission in matrix["permissions"], f"Uncatalogued API permission: {permission}")
                require(matrix["permissions"][permission]["api"], f"Internal permission exposed: {permission}")
                require(any(permission in eligible(matrix, role) for role in matrix["roles"]), "Unowned permission")
    ids: set[str] = set()
    for name, machine in lifecycle["machines"].items():
        states = set(machine["states"])
        require(machine["initial"] in states and set(machine["terminal"]).issubset(states), name)
        require(machine["unspecified"] == "DENY", f"Unspecified edges must deny: {name}")
        require(bool(machine["terminal_condition"]), f"Missing terminal condition: {name}")
        reachable = {machine["initial"]}
        for edge in machine["transitions"]:
            require(edge["id"] not in ids, f"Duplicate edge: {edge['id']}")
            ids.add(edge["id"])
            require(bool(edge["from"]) and set(edge["from"]).issubset(states) and edge["to"] in states, name)
            require(not set(edge["from"]).intersection(machine["terminal"]), f"Terminal state reopened: {name}")
            require(edge["permission"] in eligible(matrix, edge["owner"]), f"Owner cannot perform {edge['id']}")
            require(edge["transaction"] in lifecycle["transactions"], edge["id"])
            require(edge["retry"] in lifecycle["retry_policies"], edge["id"])
            require(set(edge["guards"]).issubset(lifecycle["guards"]), edge["id"])
            require({"current_grant", "writer_authority"}.issubset(edge["guards"]), edge["id"])
        for _ in states:
            for edge in machine["transitions"]:
                if reachable.intersection(edge["from"]):
                    reachable.add(edge["to"])
        require(reachable == states, f"Unreachable states: {name}: {states - reachable}")
    status = json.loads((specs / "schemas/v1/status.json").read_text())["properties"]
    for field in ["event_archive", "manifest_archive", "local_evidence"]:
        require(set(status[field]["enum"]) == set(lifecycle["machines"][field]["states"]), field)
    require(set(status["provider"]["properties"]["state"]["enum"]) == set(lifecycle["machines"]["provider"]["states"]), "Provider schema drift")
    for schema, prop, machine in [("verification", "state", "verification"), ("job-view", "state", "scheduler"), ("tenant", "status", "tenant")]:
        doc = json.loads((specs / f"schemas/v1/{schema}.json").read_text())
        require(set(doc["properties"][prop]["enum"]) == set(lifecycle["machines"][machine]["states"]), schema)
    auth_cases, transition_cases = load("authorization-cases.json")["cases"], load("transition-cases.json")["cases"]
    for case in auth_cases:
        require(authorization_allowed(matrix, case) == case["expected"], case["id"])
    for case in transition_cases:
        require(transition_allowed(lifecycle["machines"][case["machine"]], case) == case["expected"], case["id"])
    return len(matrix["roles"]), len(lifecycle["machines"]), len(auth_cases), len(transition_cases)
