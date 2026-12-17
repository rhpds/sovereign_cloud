#!/usr/bin/env python3
"""Print SSP, COO, and RHACS aggregation labels to remove.

Reads a JSON list of ClusterRoles on stdin, one object per kubernetes.core
result. Prints "name<TAB>label" lines. The deployer loads roles with
include_role, which does not register a role filter plugin, and oc has no
kubeconfig, so this script only classifies data the task already fetched.
"""

import json
import sys

AGGREGATE_LABELS = (
    "rbac.authorization.k8s.io/aggregate-to-admin",
    "rbac.authorization.k8s.io/aggregate-to-edit",
)
MUTATING_VERBS = {"create", "update", "patch", "delete", "*"}
UNSAFE_GROUPS = {
    "platform.stackrox.io",
    "ssp.kubevirt.io",
    "perses.dev",
    "observability.openshift.io",
}


def _exposes_group(rule):
    groups = set(rule.get("apiGroups") or [])
    if not groups & UNSAFE_GROUPS:
        return False
    verbs = set(rule.get("verbs") or [])
    if not verbs & MUTATING_VERBS:
        return False
    resources = [name for name in (rule.get("resources") or []) if "/" not in name]
    return bool(resources)


def unsafe_olm_role_labels(items):
    if not items:
        return []
    pairs = []
    for role in items:
        metadata = role.get("metadata") or {}
        labels = metadata.get("labels") or {}
        present = [label for label in AGGREGATE_LABELS if labels.get(label) == "true"]
        if not present:
            continue
        if not any(_exposes_group(rule) for rule in role.get("rules") or []):
            continue
        name = metadata.get("name")
        if not name:
            continue
        for label in present:
            pairs.append({"name": name, "label": label})
    return pairs


def main():
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else []
    if isinstance(data, dict):
        data = data.get("items") or data.get("resources") or []
    for pair in unsafe_olm_role_labels(data):
        print(f"{pair['name']}\t{pair['label']}")


if __name__ == "__main__":
    main()
