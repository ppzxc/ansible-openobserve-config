"""golden 특성화 fixture 입력(가명만). 원본 캡처와 새 저장소 렌더 검증이 같은 입력을 쓴다."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SOURCE_COMMIT = "d0a9088e739f959d867f15377521bd55a7a8410e"
ENDPOINT = "https://o2.example.test"


def golden_fixture() -> dict[str, Any]:
    """OpenBao fixture 문서(가명 값). 정상 출발지·로스터·별칭·임계값·제외를 모두 고정한다."""
    return {
        "inventory/services/openobserve": {"url": ENDPOINT, "org": "default", "ca_file": ""},
        "secrets/services/openobserve/admin": {
            "username": "cfg@example.com",
            "password": "API-PASSWORD-fixture",
        },
        "secrets/services/openobserve/ingest": {
            "username": "ingest@example.com",
            "password": "INGEST-TOKEN-fixture",
        },
        "secrets/services/alert/notify": {"url": "https://hooks.example.test/o2/fixture"},
        "inventory/config/openobserve_config": {
            "normal_sources": [
                {"address": "192.0.2.10", "kind": "semaphore"},
                {"address": "198.51.100.10", "kind": "office"},
            ],
            "silent_host_exceptions": [{"host": "ns9009", "expires": "2099-12-31", "reason": "fixture"}],
            "resource_exclusions": [{"host": "ns9001", "mount": "/data", "metric": "disk"}],
            "resource_thresholds": [{"host": "ns9002", "mount": "/var", "metric": "disk", "p2": 88, "p1": 93}],
            "audit_provisioning_accounts": ["deployer"],
            "appsec_hosts": ["ns9001"],
            "fortigate_syslog_roster": ["ns9003", "ns9004+ns9005"],
            "fortigate_device_aliases": {"example_fw": "ns9003"},
            "switch_syslog_roster": ["ns9001", "ns9002"],
        },
        "inventory/assets/ns9001": {"agents": {"otel": {"app_telemetry": True}}},
        "inventory/assets/ns9002": {"agents": {"otel": {"app_telemetry": False}}},
        "inventory/assets/ns9001/endpoints": {"ssh": {"protocol": "ssh", "address": "192.0.2.21", "port": 22}},
        "inventory/assets/ns9002/endpoints": {"ssh": {"protocol": "ssh", "address": "192.0.2.22", "port": 22}},
    }


def golden_extra_vars(dump_path: Path, *, with_openbao_block: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "openbao_fixture": golden_fixture(),
        "o2c_switch_syslog_roster": ["ns9001", "ns9002"],
        "o2c_switch_uplinks": [{"device": "ns9001", "port": "Gi1/0/49"}],
        "o2c_runbook_base": "https://github.com/ppzxc/infra-automation/blob/main/docs/runbooks/alerts.md",
        "o2c_render_dump": str(dump_path),
        "o2c_verify_retries": 0,
    }
    if with_openbao_block:
        out["openobserve_config_openbao"] = {"addr": "http://openbao.example.test"}
    return out


def golden_inventory() -> dict[str, Any]:
    return {
        "all": {
            "children": {
                "servers": {
                    "hosts": {
                        "ns9001": {},
                        "ns9002": {},
                    }
                }
            }
        }
    }


def write_inventory(path: Path) -> None:
    path.write_text(json.dumps(golden_inventory(), indent=2) + "\n", encoding="utf-8")


VRL_SAMPLES: dict[str, list[dict[str, Any]]] = {
    "security_semantics.vrl": [
        {
            "input": {
                "process_executable_name": "sshd",
                "host_name": "ns9001",
                "body": "Mar  5 10:11:12 host1 sshd[1234]: Accepted publickey for root from 192.0.2.5 port 51234 ssh2: RSA SHA256:abc",  # noqa: E501
            },
            "added": {
                "user_name": "root",
                "source_address": "192.0.2.5",
                "source_port": 51234,
                "event_action": "ssh_login",
                "event_outcome": "success",
            },
        },
        {
            "input": {
                "process_executable_name": "sudo",
                "host_name": "ns9001",
                "body": "Mar  5 10:11:12 host1 sudo[99]: alice : TTY=pts/0 ; PWD=/home/alice ; USER=root ; COMMAND=/usr/bin/systemctl restart nginx",  # noqa: E501
            },
            "added": {
                "user_name": "alice",
                "user_effective_name": "root",
                "process_command_line": "/usr/bin/systemctl restart nginx",
                "event_action": "sudo",
                "event_outcome": "success",
            },
        },
    ],
    "fortigate_semantics.vrl": [
        {
            "input": {
                "service_name": "fortigate-syslog",
                "host_name": "ns9001",
                "severity": 0,
                "body": 'date=2026-10-20 time=09:00:00 devname="Example_FW" type="event" subtype="system" user="admin" action="Edit" cfgpath="system.admin" status="success"',  # noqa: E501
            },
            "added": {
                "device_name": "example_fw",
                "device_id": "ns9003",
                "fortigate_log_type": "event",
                "fortigate_log_subtype": "system",
                "event_action": "edit",
                "user_name": "admin",
            },
        }
    ],
    "switch_syslog_semantics.vrl": [
        {
            "input": {
                "service_name": "switch-syslog",
                "host_name": "collector01",
                "severity": 0,
                "body": (
                    "Oct 20 17:50:01 203.0.113.6 ns9001-3560X: Oct 20 17:50:00.001 KST: "
                    "%SW_MATM-4-MACFLAP_NOTIF: Host 0011.2233.4455 in vlan 7 is flapping"
                ),
            },
            "added": {
                "device_name": "ns9001-3560x",
                "device_id": "ns9001",
                "cisco_facility": "SW_MATM",
                "cisco_mnemonic": "MACFLAP_NOTIF",
                "event_name": "SW_MATM-4-MACFLAP_NOTIF",
                "log_syslog_severity_code": 4,
                "log_syslog_severity_name": "warning",
            },
        }
    ],
}
