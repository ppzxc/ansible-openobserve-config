"""로컬 우선 입력 경로(Spec #1 / Ticket-1·8): openobserve_config_openbao 블록 없이 동작한다."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PLAYBOOK = ROOT_DIR / "playbooks" / "openobserve_config.yml"


def _inventory(tmp_path: Path, hosts=("host-a", "host-b")) -> Path:
    path = tmp_path / "hosts.yml"
    lines = ["all:", "  children:", "    servers:", "      hosts:"]
    lines += [f"        {h}: {{}}" for h in hosts]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _local_env(**overrides):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("VAULT_", "OPENOBSERVE_", "ALERT_NOTIFY_", "O2C_"))}
    env.update(
        ANSIBLE_NOCOLOR="1",
        OPENOBSERVE_ADMIN_USERNAME="cfg@example.com",
        OPENOBSERVE_ADMIN_PASSWORD="LOCAL-ADMIN-PASSWORD",
        OPENOBSERVE_INGEST_USERNAME="ingest@example.com",
        OPENOBSERVE_INGEST_PASSWORD="LOCAL-INGEST-PASSWORD",
        ALERT_NOTIFY_URL="https://hooks.example.test/local/SECRET-PATH",
    )
    env.update(overrides)
    return env


def _local_extra(endpoint="http://127.0.0.1:9", **more):
    config = {
        "normal_sources": [{"address": "192.0.2.10", "kind": "semaphore"}],
        "switch_syslog_roster": ["ns9001"],
        "fortigate_syslog_roster": ["ns9003"],
        "fortigate_device_aliases": {"example_fw": "ns9003"},
    }
    return {
        "openobserve_url": endpoint,
        "openobserve_org": "default",
        "openobserve_config": config,
        "openobserve_assets": {"host-a": {"agents": {"otel": {"app_telemetry": True}}}},
        "openobserve_endpoints": {"host-a": {"ssh": {"protocol": "ssh", "address": "192.0.2.31", "port": 22}}},
        **more,
    }


def _run(tmp_path, extra, *, env=None, args=()):
    inv = _inventory(tmp_path)
    cmd = ["ansible-playbook", "-i", str(inv), str(PLAYBOOK), "-e", json.dumps(_local_extra(**extra)), *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        cwd=ROOT_DIR,
        timeout=300,
        env=env or _local_env(),
        check=False,
    )


def test_local_mode_renders_without_openbao_and_never_prints_credentials(tmp_path):
    dump = tmp_path / "d.json"
    res = _run(tmp_path, {"o2c_render_dump": str(dump)}, args=("-vvv",))
    assert res.returncode == 0, res.stdout + res.stderr
    desired = json.loads(dump.read_text(encoding="utf-8"))
    assert desired and {o["kind"] for o in desired} >= {"alert", "function", "pipeline", "template"}
    assert "192.0.2.31" in dump.read_text(encoding="utf-8")  # 로컬 Endpoint 주소가 알림 표시 이름에 반영된다
    for secret in ("LOCAL-ADMIN-PASSWORD", "LOCAL-INGEST-PASSWORD", "SECRET-PATH"):
        assert secret not in res.stdout + res.stderr


def test_local_mode_missing_credentials_fail_before_the_dump_and_name_only_the_key(tmp_path):
    dump = tmp_path / "d.json"
    env = _local_env(OPENOBSERVE_ADMIN_PASSWORD="")
    res = _run(tmp_path, {"o2c_render_dump": str(dump)}, env=env)
    assert res.returncode != 0
    assert not dump.exists()
    assert "secrets/services/openobserve/admin: password" in res.stdout + res.stderr
    assert "LOCAL-INGEST-PASSWORD" not in res.stdout + res.stderr


def test_local_mode_changes_apply_and_rerun_is_idempotent(tmp_path):
    from test_openobserve_config import FakeO2

    srv = FakeO2()
    try:
        res = _run(tmp_path, {"o2c_verify_retries": 1, "o2c_verify_delay": 0, "openobserve_url": srv.url})
        assert res.returncode == 0, res.stdout + res.stderr
        assert srv.writes and srv.ingests
        srv.writes.clear()
        res = _run(tmp_path, {"o2c_verify_retries": 1, "o2c_verify_delay": 0, "openobserve_url": srv.url})
        assert res.returncode == 0, res.stdout + res.stderr
        assert srv.writes == []
    finally:
        srv.close()
