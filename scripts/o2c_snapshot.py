#!/usr/bin/env python3
"""현재 OpenObserve 설정을 읽기 전용으로 JSON 스냅샷한다.

운영 설정을 쓰지 않는다. 자격증명은 환경 변수로만 받고 출력 요약에는 비밀 값을 쓰지 않는다.
    OPENOBSERVE_URL=... OPENOBSERVE_ADMIN_USERNAME=... OPENOBSERVE_ADMIN_PASSWORD=... \
        uv run python scripts/o2c_snapshot.py --output /path/to/snapshot.json
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

DEFAULT_TIMEOUT = 15


class SnapshotError(Exception):
    """스냅샷 실패. 메시지에는 경로와 상태만 있다."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def _opener(verify: bool, ca_file: str) -> urllib.request.OpenerDirector:
    handlers: list[urllib.request.BaseHandler] = [_NoRedirect()]
    if not verify:
        handlers.append(urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    elif ca_file:
        handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=ca_file)))
    return urllib.request.build_opener(*handlers)


def _get_json(
    base_url: str,
    path: str,
    headers: dict[str, str],
    *,
    timeout: int = DEFAULT_TIMEOUT,
    verify: bool = True,
    ca_file: str = "",
) -> Any:
    url = base_url.rstrip("/") + path
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with _opener(verify, ca_file).open(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        raise SnapshotError(f"OpenObserve 조회 실패: {path} (HTTP {exc.code})") from None
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise SnapshotError(f"OpenObserve 접속 실패: {path} ({type(exc).__name__})") from None


def _redact_destination(doc: dict[str, Any]) -> dict[str, Any]:
    out = cast(dict[str, Any], json.loads(json.dumps(doc)))
    if isinstance(out, dict):
        if "url" in out:
            out["url"] = "<redacted>"
        if isinstance(out.get("headers"), dict):
            out["headers"] = {str(k): "<redacted>" for k in out["headers"]}
    return out


def build_snapshot(
    base_url: str,
    org: str,
    *,
    username: str,
    password: str,
    include_secrets: bool = False,
    timeout: int = DEFAULT_TIMEOUT,
    verify: bool = True,
    ca_file: str = "",
) -> dict[str, Any]:
    """OpenObserve의 설정 객체를 GET만으로 읽어 반환한다."""
    auth = base64.b64encode(f"{username}:{password}".encode()).decode()
    headers = {"Authorization": f"Basic {auth}", "Accept": "application/json"}

    def get(path: str) -> Any:
        return _get_json(base_url, path, headers, timeout=timeout, verify=verify, ca_file=ca_file)

    def items(payload: Any) -> list[Any]:
        if isinstance(payload, dict) and isinstance(payload.get("list"), list):
            return cast(list[Any], payload["list"])
        if isinstance(payload, dict) and isinstance(payload.get("data"), list):
            return cast(list[Any], payload["data"])
        return payload if isinstance(payload, list) else []

    templates = items(get(f"/api/{org}/alerts/templates"))
    destinations = items(get(f"/api/{org}/alerts/destinations"))
    functions = items(get(f"/api/{org}/functions"))
    pipelines = items(get(f"/api/{org}/pipelines"))
    alert_list = items(get(f"/api/v2/{org}/alerts"))
    alerts: list[Any] = []
    for alert in alert_list:
        alert_id = alert.get("alert_id") if isinstance(alert, dict) else None
        if alert_id:
            alerts.append(get(f"/api/v2/{org}/alerts/{alert_id}"))
        else:
            alerts.append(alert)
    try:
        trace_streams = items(get(f"/api/{org}/streams?type=traces"))
    except SnapshotError as exc:
        if "HTTP 404" in str(exc):
            trace_streams = []
        else:
            raise
    if not include_secrets:
        destinations = [_redact_destination(d) if isinstance(d, dict) else d for d in destinations]
    return {
        "captured_at": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "org": org,
        "redacted": not include_secrets,
        "templates": templates,
        "destinations": destinations,
        "functions": functions,
        "pipelines": pipelines,
        "alerts": alerts,
        "trace_streams": trace_streams,
        "counts": {
            "template": len(templates),
            "destination": len(destinations),
            "function": len(functions),
            "pipeline": len(pipelines),
            "alert": len(alerts),
            "trace_stream": len(trace_streams),
        },
    }


def _write_json(path: Path, payload: dict[str, Any], *, force: bool) -> None:
    if path.exists() and not force:
        raise SnapshotError(f"출력 파일이 이미 있습니다: {path} (덮어쓰려면 --force)")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    os.chmod(path, 0o600)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OpenObserve 설정 읽기 전용 스냅샷")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-url", default=os.environ.get("OPENOBSERVE_URL", ""))
    parser.add_argument("--org", default=os.environ.get("OPENOBSERVE_ORG", "default"))
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--ca-file", default=os.environ.get("OPENOBSERVE_CA_FILE", ""))
    parser.add_argument("--insecure", action="store_true", help="TLS 검증을 끈다(권장하지 않음)")
    parser.add_argument("--include-secrets", action="store_true", help="destination URL·헤더를 가리지 않는다")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    base_url = args.base_url.rstrip("/")
    if not base_url or not base_url.startswith(("http://", "https://")):
        print("OPENOBSERVE_URL 또는 --base-url(http(s)://)이 필요합니다", file=sys.stderr)
        return 2
    username = os.environ.get("OPENOBSERVE_ADMIN_USERNAME", "")
    password = os.environ.get("OPENOBSERVE_ADMIN_PASSWORD", "")
    if not username or not password:
        print("OPENOBSERVE_ADMIN_USERNAME·OPENOBSERVE_ADMIN_PASSWORD 환경 변수가 필요합니다", file=sys.stderr)
        return 2
    try:
        snapshot = build_snapshot(
            base_url,
            args.org,
            username=username,
            password=password,
            include_secrets=args.include_secrets,
            timeout=args.timeout,
            verify=not args.insecure,
            ca_file=args.ca_file,
        )
        _write_json(args.output, snapshot, force=args.force)
    except SnapshotError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("OpenObserve 스냅샷 저장 완료: " + ", ".join(f"{k}={v}" for k, v in snapshot["counts"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
