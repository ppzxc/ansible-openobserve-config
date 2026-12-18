"""OpenBao AppRole 정책·읽는 문서 경로·로컬 입력 계약(Spec #1 / Ticket-8)."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ROLE = ROOT / "collections" / "ansible_collections" / "ppzxc" / "openobserve_config" / "roles" / "openobserve_config"


def _required() -> dict[str, list[str]]:
    return yaml.safe_load((ROLE / "vars" / "main.yml").read_text(encoding="utf-8"))[
        "openobserve_config_openbao_required"
    ]


def _allowed(policy: str) -> set[str]:
    text = (ROOT / "openbao" / "policies" / f"{policy}.hcl").read_text(encoding="utf-8")
    return set(re.findall(r'path\s+"([^"]+)"', text))


def _matches(pattern: str, allowed: str) -> bool:
    if allowed.endswith("*"):
        return pattern.startswith(allowed[:-1])
    if "+" in allowed:
        regex = "^" + "[^/]+".join(re.escape(p) for p in allowed.split("+")) + "$"
        return re.fullmatch(regex, pattern) is not None
    return pattern == allowed


def test_approle_name_policies_and_read_paths_cover_the_declared_documents():
    roles = yaml.safe_load((ROOT / "openbao" / "roles.yml").read_text(encoding="utf-8"))
    family = roles["families"]["openobserve_config"]
    assert family["policies"] == [
        "inventory-base",
        "inventory-assets",
        "openobserve-admin",
        "openobserve-ingest",
        "alert-notify",
        "config-openobserve-config",
    ]
    assert family["token_max_ttl"] == 3600
    allowed: list[str] = []
    for policy in family["policies"]:
        for path in _allowed(policy):
            allowed.append(path.replace("/data/", "/", 1))
    for pattern in _required():
        assert any(_matches(pattern, a) for a in allowed), pattern


def test_parallel_period_contract_is_documented_with_the_same_approle_and_paths():
    text = (ROOT / "docs" / "openbao.md").read_text(encoding="utf-8")
    for needle in (
        "openobserve_config",
        "VAULT_ADDR",
        "VAULT_ROLE_ID",
        "VAULT_SECRET_ID",
        "inventory/services/openobserve",
        "secrets/services/openobserve/admin",
        "inventory/assets/<ns>/endpoints",
    ):
        assert needle in text, needle


def test_optional_job_config_schema_covers_documented_keys_and_rejects_bad_types():
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import openbao_validation as ov

    ok = {
        "normal_sources": [{"address": "192.0.2.10", "kind": "semaphore"}],
        "silent_host_exceptions": [{"host": "ns9000", "expires": "2030-01-01"}],
        "resource_exclusions": [{"host": "ns9000", "mount": "/data", "metric": "disk"}],
        "resource_thresholds": [{"host": "ns9000", "p2": 90, "p1": 95}],
        "audit_provisioning_accounts": ["deployer"],
        "appsec_hosts": ["ns9000"],
        "fortigate_syslog_roster": ["ns9000"],
        "fortigate_device_aliases": {"example_fw": "ns9000"},
        "switch_syslog_roster": ["ns9000"],
    }
    assert ov.validate_document("inventory/config/openobserve_config", ok) == []
    for bad in (
        {"switch_syslog_roster": "ns9000"},
        {"normal_sources": [{"address": "192.0.2.10"}]},
        {"silent_host_exceptions": [{"host": "ns9000"}]},
        {"resource_thresholds": [{"host": "ns9000", "p2": "90"}]},
    ):
        assert ov.validate_document("inventory/config/openobserve_config", bad), bad
