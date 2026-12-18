# ansible-openobserve-config

OpenObserve 설정 as code를 관리하는 Ansible playbook 프로젝트다. OpenObserve의 VRL ingest 함수, 파이프라인, 통지 대상(webhook), 알림 규칙, 알림 검증 단계를 저장소 정의 하나로 관리하고 OpenObserve API로 반영한다. 호스트에는 접속하지 않는 컨트롤러 전용 프로젝트다.

원본은 `infra-automation` 커밋 `d0a9088e739f959d867f15377521bd55a7a8410e`이며, 분리 이유와 범위는 [ADR-0001](docs/adr/0001-split-openobserve-config-from-infra-automation.md)에 있다.

## 빠른 시작

```bash
uv sync
uv run ansible-galaxy collection install -r collections/requirements.yml -p collections
```

### 로컬 모드(기본)

`openobserve_config_openbao` 블록이 없으면 로컬 모드로 동작한다. 인증 값은 환경 변수로만 받는다.

```bash
export OPENOBSERVE_ADMIN_USERNAME='cfg@example.com'
export OPENOBSERVE_ADMIN_PASSWORD='...'
export OPENOBSERVE_INGEST_USERNAME='ingest@example.com'
export OPENOBSERVE_INGEST_PASSWORD='...'
export ALERT_NOTIFY_URL='https://hooks.example.test/o2/...'
# 선택: ALERT_NOTIFY_TOKEN, ALERT_NOTIFY_AUTH_HEADER
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml --check
```

인벤토리 변수로 `openobserve_url`(필수), `openobserve_org`(기본 `default`), `openobserve_ca_file`(선택), `openobserve_config`(작업 설정 선택), `openobserve_assets`·`openobserve_endpoints`(호스트별 Asset/Endpoints 선택)을 준다. 예시는 `inventory/hosts.yml.example`을 본다.

### OpenBao 모드

인벤토리나 실행 변수에 비밀이 아닌 `openobserve_config_openbao` 블록을 둔다. 인증은 `VAULT_ADDR`·`VAULT_ROLE_ID`·`VAULT_SECRET_ID` 환경 변수로만 받고 플레이당 한 번 로그인한다.

```yaml
openobserve_config_openbao:
  addr: https://openbao.example.test
  namespace: infra
  # docs: {openobserve_service: inventory/services/openobserve, assets_prefix: inventory/assets}
```

읽는 문서와 필수 키, AppRole 정책 계약은 [docs/openbao.md](docs/openbao.md)를 본다. 선택 문서 404는 빈 값, 필수 문서 누락·403·연결 오류는 OpenObserve 요청 전에 실패한다.

### 실행 모드

```bash
# 계획만: 읽기·계획 출력(이름만)하고 쓰기 없음
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml --check
# 계획 전용 정상 종료(쓰기·주입·검증 없음)
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml -e o2c_plan_only=true
# 반영 + 알림 검증
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml
```

두 번째 실행은 변경 0건이어야 한다. 모든 API 태스크는 `no_log`, 자격증명 사실은 `cacheable: false`, 출력에는 객체 이름만 나온다. 자세한 동작과 변수는 [docs/spec/openobserve_config.md](docs/spec/openobserve_config.md)를 본다.

## 품질 게이트

```bash
uv run ansible-galaxy collection install -r collections/requirements.yml -p collections
bash scripts/secret-scan.sh --all
uv run python scripts/check_infra_details.py --all
uv run python scripts/check_doc_links.py
uv run python scripts/validate_specs.py
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run ansible-lint --nocolor
bash -n scripts/*.sh
uv run pip-audit --strict
uv run ansible-galaxy collection build --force --output-path dist collections/ansible_collections/ppzxc/openobserve_config
bash scripts/run-fast-tests.sh          # 빠른 pytest(커밋 hook)
uv run pytest -n 4 --dist loadgroup     # 전체 pytest(PR CI)
```

lefthook pre-commit은 같은 정적 검사와 빠른 pytest를 돌린다. 공개 저장소이므로 실제 IP·호스트명·관리번호·주소·토큰은 쓰지 않고 fixture·문서에는 가명(RFC 5737, `example.com`/`.test`)만 쓴다. VRL 테스트는 `vrl` CLI(`VRL_BIN` 또는 PATH)가 있으면 돌고 없으면 건너뛴다. CI는 전용 `vrl` job에서 `vrl` CLI 0.41.0을 고정 설치해 VRL 테스트를 따로 실행한다. PR CI는 GitHub Actions를 commit SHA로 고정하고, SHA/버전 갱신은 Dependabot이 담당한다.

CI 구성은 정적 검사(`lint`), 고정 VRL 도구(`vrl`), 전체 pytest 6분할(`pytest`), CodeQL, Dependency Review, OpenSSF Scorecard, 야간 전체 테스트(`nightly`)로 나뉜다. 테스트 결과는 JUnit XML·커버리지 XML 아티팩트로 남는다. 보안 제보는 `SECURITY.md`, 기여·릴리스 절차는 `CONTRIBUTING.md`를 본다.

golden 특성화 fixture는 `uv run python scripts/golden/capture_golden.py --source <infra-automation 경로>`(검증은 `--check`)로 다시 뜬다. 결과는 `tests/golden/`에 있고 원본 기준 커밋과 의도된 이탈은 `manifest.json`·ADR-0001에 있다.

## 구조

```text
playbooks/openobserve_config.yml   진입점(localhost, 컨트롤러 전용 롤 호출)
playbooks/site.yml, site.yml       같은 진입점을 부르는 site playbook
inventory/hosts.yml(.example)      예시 인벤토리(가명 호스트)
collections/ansible_collections/ppzxc/openobserve_config/
  roles/openobserve_config/        tasks·defaults·vars·VRL·alert_fixtures
  plugins/module_utils/            순수 렌더링·계획·검증 로직과 OpenBao 읽기
  plugins/filter/                  얇은 필터 어댑터
  plugins/modules/o2c_http.py      HTTP 요청 목록 일괄 처리 모듈
  plugins/lookup/                  OpenBao 문서 읽기 lookup
docs/adr/0001-...                  분리 결정·범위·의도된 이탈·이벤트 계약
docs/spec/openobserve_config.md    3-Way 스펙 표와 정의·변수·검증
docs/openbao.md                    OpenBao 입력·AppRole 계약
docs/semaphore-setup.md            Semaphore 템플릿·병행 대조·예약 전환
docs/runbooks/                     런북 링크 정책과 alerts.md 사본
schemas/openbao/                   OpenBao 문서 스키마·대응표
openbao/                           AppRole 정책 계약과 HCL
scripts/                           품질 게이트·golden 캡처·OpenBao 검증
tests/                             pytest(순수 로직, 가짜 서버 E2E, golden)
```

## Semaphore 템플릿

이름은 `[구성] 로그 플랫폼 설정 반영 (OpenObserve)`, 저장소는 `ansible-openobserve-config`, 인벤토리는 `servers` 그룹을 포함한 인벤토리, Environment는 기존 `openobserve_config` AppRole 정책(`VAULT_ADDR`·`VAULT_ROLE_ID`·`VAULT_SECRET_ID`)을 쓴다. 수동 실행이며 계획 전용·병행 대조·예약 전환 절차는 [docs/semaphore-setup.md](docs/semaphore-setup.md)에 있다.
