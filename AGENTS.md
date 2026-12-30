# AGENTS.md

OpenObserve 설정 as code Ansible playbook 프로젝트다. 먼저 `GLOSSARY.md`, `docs/adr/0001-split-openobserve-config-from-infra-automation.md`,
`docs/spec/openobserve_config.md`를 읽는다.

## 규칙

- **컨트롤러 전용**: localhost에서 OpenObserve REST API만 호출한다. 대상 호스트에 접속·변경하지 않는다.
- **순수 로직은 컬렉션**: 렌더링·계획·검증·입력 검증은 `collections/ansible_collections/ppzxc/openobserve_config/plugins/module_utils/`의 순수 Python,
  filter·module·lookup은 얇은 어댑터다. 롤·플러그인은 FQCN으로 부른다.
- **로컬 우선**: `openobserve_config_openbao` 블록이 없으면 인벤토리 변수와 환경 변수 자격증명으로 동작한다. 인증 값은 환경 변수로만 받는다.
- **비밀 비노출**: 모든 API 태스크는 `no_log: true`, 자격증명 사실은 `cacheable: false`, 출력·실패 메시지에는 객체 이름·키 이름·상태만 쓴다.
- **요청 전 검증**: 목록·임계·SQL 삽입 값은 `O2C-002`에서 형식을 검증하고 값 없이 실패한다.
- **3-Way Spec**: 태스크 이름 `[O2C-NNN]` ↔ `docs/spec/openobserve_config.md` 표 ↔ `@pytest.mark.spec("O2C-NNN")`을 1:1로 맞춘다.
  `uv run python scripts/validate_specs.py`.
- **테스트 먼저/골든**: 원본 테스트와 `tests/golden/`(원본 `d0a9088`)을 기준으로 구현한다. 시각·실행 ID는 주입한다.
- **공개 저장소**: 가명만 쓴다(RFC 5737 IP, `example.com`/`.test`, `ns9001` 같은 가명 관리번호). 시크릿·실제 주소·운영 결과를 커밋하지 않는다.
- **정본**: 알림·런북은 이 저장소가 정본이다(infra-automation의 원본 기능은 삭제됐다). OpenBao AppRole·정책·스키마의 정본은 infra-automation이다.

## 명령

```sh
uv sync
uv run ansible-galaxy collection install -r collections/requirements.yml -p collections
bash scripts/run-fast-tests.sh          # 빠른 테스트(커밋 hook)
uv run pytest -n 4 --dist loadgroup     # 전체 테스트(ansible-playbook E2E 포함)
uv run python scripts/validate_specs.py
uv run python scripts/check_infra_details.py --all
bash scripts/secret-scan.sh --all
```
