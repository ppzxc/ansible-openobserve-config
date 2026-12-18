# 기여 지침

## 개발 환경

```sh
uv sync
uv run ansible-galaxy collection install -r collections/requirements.yml -p collections
lefthook install   # lefthook이 설치된 환경에서
```

## 변경 전후 확인

```sh
bash scripts/secret-scan.sh --all
uv run python scripts/check_infra_details.py --all
uv run python scripts/check_doc_links.py
uv run python scripts/validate_specs.py
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run ansible-lint --nocolor
bash scripts/run-fast-tests.sh
uv run pytest -n 4 --dist loadgroup --timeout=900
```

- 공개 저장소 규칙을 지킨다. 실제 IP·호스트명·관리번호·주소·별칭·토큰·운영 결과를 코드·문서·fixture·이슈에 쓰지 않는다.
- 동작이나 태스크 이름을 바꾸면 `docs/spec/openobserve_config.md`의 스펙 표와 `@pytest.mark.spec` 검증을 함께 갱신한다.
- OpenBao 문서 경로·필수 키·정책을 바꾸면 `vars/main.yml`, `schemas/openbao/`, `openbao/`, `docs/openbao.md`를 함께 갱신한다.
- 알림·VRL·fixture를 바꾸면 원본 기준 커밋 `d0a9088`의 golden을 확인하고 의도된 이탈이면 ADR-0001에 근거를 적는다.
- 커밋 전 `--no-verify`를 쓰지 않는다. Conventional Commits 형식(`feat:`, `fix:`, `docs:`, `test:`, `ci:`)을 권장한다.
- PR은 작게 유지하고 `## Why`, `## What changed`, `## Scope`, `## Tradeoffs`, `## Blast Radius`, `## Verification`을 채운다.

## 릴리스

1. `pyproject.toml`과 `collections/ansible_collections/ppzxc/openobserve_config/galaxy.yml`의 버전을 맞춘다.
2. 컬렉션 `CHANGELOG.md`에 변경을 추가하고 `uv run ansible-galaxy collection build --force collections/ansible_collections/ppzxc/openobserve_config`로 빌드를 확인한다.
3. 전체 품질 게이트와 전체 pytest가 통과한 커밋에 `vX.Y.Z` 태그를 만들고 GitHub Release를 발행한다.
4. OpenBao 정책·Semaphore Environment·스키마 호환성 변경은 릴리스 노트에 명시한다.
