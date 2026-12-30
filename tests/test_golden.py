"""원본 d0a9088 golden 특성화 fixture 검증(Spec #1 / Ticket-2)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
GOLDEN = ROOT_DIR / "tests" / "golden"
sys.path.insert(0, str(ROOT_DIR / "scripts"))
from golden_inputs import SOURCE_COMMIT, golden_extra_vars, write_inventory  # noqa: E402


def _load(name: str):
    return json.loads((GOLDEN / name).read_text(encoding="utf-8"))


def test_golden_manifest_names_the_source_commit_and_covers_every_object_kind():
    manifest = _load("manifest.json")
    assert manifest["source_commit"] == SOURCE_COMMIT
    assert manifest["counts"] == {
        "destination": 1,
        "alert": 94,
        "function": 3,
        "pipeline": 2,
        "template": 1,
        "trace_stream": 1,
    }
    destination = _load("destination.json")
    assert destination["body"]["url"] == "<redacted>"
    assert set(destination["body"]["headers"]) == {"Content-Type"}
    assert all(d["reason"].startswith("ADR-0001") for d in manifest["intended_deviations"])


def test_golden_vrl_samples_cover_the_three_functions():
    samples = _load("vrl_samples.json")
    assert set(samples) == {"security_semantics.vrl", "fortigate_semantics.vrl", "switch_syslog_semantics.vrl"}
    for prog, cases in samples.items():
        assert cases and all(c["input"]["body"] and c["added"] for c in cases), prog


def test_committed_golden_is_from_the_original_reference_commit():
    assert (GOLDEN / "desired.json").exists()
    desired = _load("desired.json")
    kinds = {o["kind"] for o in desired}
    assert kinds == {"alert", "function", "pipeline", "template", "trace_stream"}
    manifest = _load("manifest.json")
    assert sorted(o["name"] for o in desired if o["kind"] == "alert") == manifest["alert_names"]
    assert "infra-alert-selftest" in manifest["alert_names"]


@pytest.fixture(scope="session")
def rendered_with_golden_inputs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("o2c-golden")
    inventory = tmp / "hosts.yml"
    write_inventory(inventory)
    dump = tmp / "desired.json"
    extra = tmp / "extra.json"
    extra.write_text(json.dumps(golden_extra_vars(dump, with_openbao_block=True), ensure_ascii=False), encoding="utf-8")
    ansible = os.environ.get("ANSIBLE_PLAYBOOK") or shutil.which("ansible-playbook")
    assert ansible
    res = subprocess.run(
        [
            ansible,
            "-i",
            str(inventory),
            str(ROOT_DIR / "playbooks" / "openobserve_config.yml"),
            "-e",
            f"@{extra}",
        ],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=dict(os.environ, ANSIBLE_NOCOLOR="1"),
        timeout=300,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    return json.loads(dump.read_text(encoding="utf-8"))


# 원본에 없고 이 저장소에서 새로 만든 알림. golden은 원본 그대로 둔다.
ADDED_AFTER_MIGRATION = {"infra-certwarden-cycle-failure"}
# 원본에 있지만 이 저장소에서 정의를 바꾼 알림. 렌더링과 golden 양쪽에서 뺀다.
CHANGED_AFTER_MIGRATION = {"infra-switch-interface-out-errors"}


def test_new_render_matches_the_original_golden(rendered_with_golden_inputs):
    not_compared = ADDED_AFTER_MIGRATION | CHANGED_AFTER_MIGRATION
    migrated = [o for o in rendered_with_golden_inputs if o["name"] not in not_compared]
    assert migrated == [o for o in _load("desired.json") if o["name"] not in CHANGED_AFTER_MIGRATION]


def test_golden_capture_check_is_deterministic_when_the_source_repository_is_available():
    source = os.environ.get("INFRA_AUTOMATION_DIR")
    candidates = [Path(source)] if source else []
    candidates += [Path.home() / "projects" / "infra-automation", ROOT_DIR.parent / "infra-automation"]
    repo = next((p for p in candidates if (p / ".git").exists()), None)
    if repo is None:
        pytest.skip("infra-automation source repository is not available")
    res = subprocess.run(
        [
            sys.executable,
            str(ROOT_DIR / "scripts" / "golden" / "capture_golden.py"),
            "--source",
            str(repo),
            "--no-fetch",
            "--check",
        ],
        capture_output=True,
        text=True,
        cwd=ROOT_DIR,
        timeout=300,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr
