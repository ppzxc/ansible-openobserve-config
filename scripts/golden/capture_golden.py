#!/usr/bin/env python3
"""원본 기준(d0a9088) golden 특성화 fixture를 캡처하거나 검증한다.

원본 저장소의 워크트리·브랜치를 건드리지 않고 `git archive <sha>`로 임시 디렉터리에 꺼내 렌더링한다.
    uv run python scripts/golden/capture_golden.py --source ~/projects/infra-automation
    uv run python scripts/golden/capture_golden.py --source ~/projects/infra-automation --check
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from golden_inputs import SOURCE_COMMIT, VRL_SAMPLES, golden_extra_vars, write_inventory  # noqa: E402

GOLDEN_DIR = ROOT / "tests" / "golden"


def _run(cmd: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)


def _default_source() -> Path:
    env = os.environ.get("INFRA_AUTOMATION_DIR")
    candidates = [Path(env)] if env else []
    candidates += [Path.home() / "projects" / "infra-automation", ROOT.parent / "infra-automation"]
    for path in candidates:
        if path.exists():
            return path
    return candidates[-1]


def _extract_source(source: Path, dest: Path, *, fetch: bool) -> None:
    if fetch:
        subprocess.run(["git", "-C", str(source), "fetch", "origin", "--quiet"], check=False)
    check = subprocess.run(
        ["git", "-C", str(source), "cat-file", "-e", f"{SOURCE_COMMIT}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    if check.returncode != 0:
        raise SystemExit(
            f"원본 저장소 {source}에 기준 커밋 {SOURCE_COMMIT}이 없습니다. git fetch origin 뒤 다시 실행하세요."
        )
    archive = subprocess.run(["git", "-C", str(source), "archive", SOURCE_COMMIT], capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as tar:
        tar.extractall(dest, filter="data")


def capture(source: Path, *, fetch: bool = True) -> dict[str, Any]:
    ansible = os.environ.get("ANSIBLE_PLAYBOOK") or shutil.which("ansible-playbook")
    if not ansible:
        raise SystemExit("ansible-playbook을 찾을 수 없습니다. `uv sync` 후 실행하세요.")
    with tempfile.TemporaryDirectory(prefix="o2c-golden-") as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / "source"
        src.mkdir()
        _extract_source(source, src, fetch=fetch)
        # 원본 렌더링 덤프는 destination을 뺀다. 임시 사본에서만 destination까지 덤프해
        # 비밀 필드(url·headers)를 가린 golden을 만든다.
        tasks = src / "roles" / "openobserve_config" / "tasks" / "main.yml"
        text = tasks.read_text(encoding="utf-8")
        text = text.replace(
            "o2c_desired_objects | rejectattr('secret') | list | to_json", "o2c_desired_objects | list | to_json"
        )
        tasks.write_text(text, encoding="utf-8")
        inventory = tmp_path / "hosts.yml"
        write_inventory(inventory)
        dump = tmp_path / "desired.json"
        extra = tmp_path / "extra.json"
        extra.write_text(json.dumps(golden_extra_vars(dump), ensure_ascii=False), encoding="utf-8")
        env = dict(os.environ, ANSIBLE_NOCOLOR="1")
        res = subprocess.run(
            [ansible, "-i", str(inventory), str(src / "playbooks" / "openobserve_config.yml"), "-e", f"@{extra}"],
            cwd=src,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            env=env,
            timeout=300,
            check=False,
        )
        if res.returncode != 0:
            raise SystemExit("원본 렌더링 실패:\n" + res.stdout + res.stderr)
        all_objects = json.loads(dump.read_text(encoding="utf-8"))
    destination = next(o for o in all_objects if o["kind"] == "destination")
    cleaned_destination = {
        "kind": "destination",
        "name": destination["name"],
        "body": {
            **{k: v for k, v in destination["body"].items() if k not in ("url", "headers")},
            "url": "<redacted>",
            "headers": {"Content-Type": destination["body"]["headers"].get("Content-Type")},
        },
    }
    desired = [o for o in all_objects if not o.get("secret")]
    manifest = {
        "source_commit": SOURCE_COMMIT,
        "counts": {
            "destination": 1,
            **{kind: sum(1 for o in desired if o["kind"] == kind) for kind in sorted({o["kind"] for o in desired})},
        },
        "alert_names": sorted(o["name"] for o in desired if o["kind"] == "alert"),
        "intended_deviations": [
            {
                "area": "defaults.o2c_switch_syslog_roster",
                "golden_input": "explicit pseudonym roster [ns9001, ns9002]",
                "reason": "ADR-0001: actual management numbers leave defaults and come from OpenBao or inventory",
                "affected": ["infra-switch-syslog-silent"],
            }
        ],
    }
    return {"desired": desired, "destination": cleaned_destination, "manifest": manifest, "vrl_samples": VRL_SAMPLES}


def _render_outputs(captured: dict[str, Any]) -> dict[str, str]:
    return {
        "desired.json": json.dumps(captured["desired"], ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "destination.json": json.dumps(captured["destination"], ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "manifest.json": json.dumps(captured["manifest"], ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "vrl_samples.json": json.dumps(captured["vrl_samples"], ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=_default_source(), help="infra-automation 저장소 경로")
    parser.add_argument("--check", action="store_true", help="기존 golden과 같은지 확인만 한다")
    parser.add_argument("--no-fetch", action="store_true", help="git fetch origin을 생략한다")
    args = parser.parse_args(argv)
    captured = capture(args.source, fetch=not args.no_fetch)
    outputs = _render_outputs(captured)
    if args.check:
        bad = [
            name
            for name, text in outputs.items()
            if not (GOLDEN_DIR / name).exists() or (GOLDEN_DIR / name).read_text(encoding="utf-8") != text
        ]
        if bad:
            print("golden 불일치: " + ", ".join(bad))
            return 1
        print("golden 일치")
        return 0
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (GOLDEN_DIR / name).write_text(text, encoding="utf-8")
    print(f"golden 캡처 완료: {GOLDEN_DIR} ({captured['manifest']['counts']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
