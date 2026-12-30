#!/usr/bin/env python3
"""Markdown 상대 링크 검사. 외부 URL·순수 앵커는 건너뛰고 로컬 파일 링크만 확인한다."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SKIP_DIRS = {".git", ".venv", "node_modules"}


def _iter_markdown() -> list[Path]:
    files = [ROOT / name for name in ("README.md", "README.ko.md", "AGENTS.md", "GLOSSARY.md")]
    files += sorted(p for p in (ROOT / "docs").rglob("*.md"))
    return [p for p in files if p.exists()]


def main() -> int:
    missing: list[str] = []
    for path in _iter_markdown():
        text = path.read_text(encoding="utf-8")
        for match in LINK.finditer(text):
            target = match.group(1).strip().split()[0].strip("<>")
            target = target.split("#", 1)[0]
            if not target or "://" in target or target.startswith(("mailto:", "tel:")):
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                missing.append(f"{path.relative_to(ROOT)} -> {target}")
    if missing:
        print("깨진 로컬 문서 링크:")
        for item in missing:
            print(f"  {item}")
        return 1
    print(f"문서 로컬 링크 확인 완료 ({len(_iter_markdown())}개 파일)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
