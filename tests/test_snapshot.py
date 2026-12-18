"""OpenObserve 읽기 전용 스냅샷 스크립트(Spec #1 / Ticket-2·3 보조)."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

from test_openobserve_config import FakeO2

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPT = ROOT_DIR / "scripts" / "o2c_snapshot.py"


def test_snapshot_redacts_destination_secrets_by_default():
    from o2c_snapshot import _redact_destination

    doc = {
        "name": "d",
        "url": "https://hooks.example.test/secret",
        "headers": {"Authorization": "secret", "Content-Type": "text/plain"},
    }
    redacted = _redact_destination(doc)
    assert redacted["url"] == "<redacted>"
    assert redacted["headers"] == {"Authorization": "<redacted>", "Content-Type": "<redacted>"}
    assert doc["url"] == "https://hooks.example.test/secret"  # 원본은 바꾸지 않는다


def test_snapshot_reads_the_current_configuration_read_only_and_writes_0600(tmp_path):
    srv = FakeO2()
    try:
        srv.store["template"]["t1"] = {"name": "t1", "body": "x", "type": "http"}
        srv.store["destination"]["d1"] = {
            "name": "d1",
            "url": "https://hooks.example.test/secret",
            "headers": {"X-Test": "secret"},
        }
        srv.store["function"]["f1"] = {"name": "f1", "function": ".", "params": "row"}
        srv.store["pipeline"]["p1"] = {"name": "p1", "pipeline_id": "pid1", "version": 1}
        srv.store["alert"]["a1"] = {"alert_id": "aid1", "name": "a1", "enabled": True, "stream_name": "security_logs"}
        out = tmp_path / "snapshot.json"
        env = {
            **os.environ,
            "OPENOBSERVE_URL": srv.url,
            "OPENOBSERVE_ORG": "default",
            "OPENOBSERVE_ADMIN_USERNAME": "cfg@example.com",
            "OPENOBSERVE_ADMIN_PASSWORD": "SNAPSHOT-PASSWORD",
        }
        res = subprocess.run(
            [sys.executable, str(SCRIPT), "--output", str(out)],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
            check=False,
        )
        assert res.returncode == 0, res.stdout + res.stderr
        assert "SNAPSHOT-PASSWORD" not in res.stdout + res.stderr
        assert stat.S_IMODE(out.stat().st_mode) == 0o600
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["counts"]["template"] == 1 and data["counts"]["alert"] == 1
        assert data["destinations"][0]["url"] == "<redacted>"
        assert data["destinations"][0]["headers"] == {"X-Test": "<redacted>"}
        assert srv.writes == []  # 읽기 전용
    finally:
        srv.close()
