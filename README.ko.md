# ansible-openobserve-config

[English](README.md) | **한국어**

이 프로젝트는 OpenObserve 설정을 코드로 관리하는 Ansible playbook이다. 저장소의 정의 하나로 다음 항목을 관리한다.

- VRL ingest 함수
- 파이프라인
- 통지 대상(webhook)
- 알림 규칙
- 알림 검증 단계

playbook은 이 정의를 OpenObserve API로 반영한다. 컨트롤러에서만 동작하며 대상 호스트에는 접속하지 않는다.

원본은 `infra-automation`의 커밋 `d0a9088e739f959d867f15377521bd55a7a8410e`이다. 분리 이유와 범위는 [ADR-0001](docs/adr/0001-split-openobserve-config-from-infra-automation.md)에 있다.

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

다음 값은 인벤토리 변수로 지정한다. 예시는 `inventory/hosts.yml.example`에 있다.

| 변수 | 필수 | 내용 |
|---|---|---|
| `openobserve_url` | 예 | OpenObserve 주소 |
| `openobserve_org` | 아니요 | 조직 이름(기본 `default`) |
| `openobserve_ca_file` | 아니요 | CA 파일 |
| `openobserve_config` | 아니요 | 작업 설정 |
| `openobserve_assets` | 아니요 | 호스트별 Asset |
| `openobserve_endpoints` | 아니요 | 호스트별 Endpoints |

### OpenBao 모드

인벤토리나 실행 변수에 `openobserve_config_openbao` 블록을 둔다. 이 블록에는 비밀 값을 넣지 않는다. 인증 값은 `VAULT_ADDR`, `VAULT_ROLE_ID`, `VAULT_SECRET_ID` 환경 변수로만 받는다. playbook은 플레이마다 한 번 로그인한다.

```yaml
openobserve_config_openbao:
  addr: https://openbao.example.test
  namespace: infra
  # docs: {openobserve_service: inventory/services/openobserve, assets_prefix: inventory/assets}
```

읽는 문서, 필수 키, AppRole 정책 계약은 [docs/openbao.md](docs/openbao.md)에 있다.

- 선택 문서가 404이면 빈 값으로 처리한다.
- 필수 문서가 없으면 playbook은 OpenObserve에 요청하기 전에 실패한다.
- 어느 문서든 403이나 연결 오류가 나도 같은 시점에 실패한다.

### 실행 모드

```bash
# 계획만: 읽고 계획(이름만)을 출력하며 쓰지 않는다
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml --check
# 계획 전용 정상 종료(쓰기, 주입, 검증 없음)
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml -e o2c_plan_only=true
# 반영하고 알림을 검증한다
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml
```

같은 설정으로 두 번째 실행하면 변경이 0건이어야 한다.

- 모든 API 태스크는 `no_log`를 사용한다.
- 자격증명 사실은 `cacheable: false`이다.
- 출력에는 객체 이름만 나온다.

자세한 동작과 변수는 [docs/spec/openobserve_config.md](docs/spec/openobserve_config.md)에 있다.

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

lefthook pre-commit은 같은 정적 검사와 빠른 pytest를 실행한다.

이 저장소는 공개 저장소이다. 실제 IP, 호스트명, 관리번호, 주소, 토큰을 쓰지 않는다. fixture와 문서에는 가명(RFC 5737, `example.com`, `.test`)만 쓴다.

VRL 테스트는 `vrl` CLI(`VRL_BIN` 또는 PATH)가 있으면 실행하고, 없으면 건너뛴다. CI의 `vrl` job은 `vrl` CLI 0.41.0을 고정 설치해 VRL 테스트를 따로 실행한다. PR CI는 GitHub Actions를 commit SHA로 고정한다. Dependabot이 SHA와 버전을 갱신한다.

CI는 다음 작업으로 구성한다.

- 정적 검사(`lint`)
- 고정 버전의 VRL 도구(`vrl`)
- 전체 pytest 6분할(`pytest`)
- CodeQL
- Dependency Review
- OpenSSF Scorecard
- 야간 전체 테스트(`nightly`)

CI는 테스트 결과를 JUnit XML과 커버리지 XML 아티팩트로 남긴다. 보안 제보 방법은 `SECURITY.md`에 있다. 기여와 릴리스 절차는 `CONTRIBUTING.md`에 있다.

golden 특성화 fixture는 다음 명령으로 다시 만든다. 검증만 하려면 `--check`를 붙인다.

```bash
uv run python scripts/golden/capture_golden.py --source <infra-automation 경로>
```

결과는 `tests/golden/`에 있다. 원본 기준 커밋과 의도된 이탈은 `manifest.json`과 ADR-0001에 있다.

## 구조

```text
playbooks/openobserve_config.yml   진입점(localhost, 컨트롤러 전용 롤 호출)
playbooks/site.yml, site.yml       같은 진입점을 부르는 site playbook
inventory/hosts.yml(.example)      예시 인벤토리(가명 호스트)
collections/ansible_collections/ppzxc/openobserve_config/
  roles/openobserve_config/        tasks, defaults, vars, VRL, alert_fixtures
  plugins/module_utils/            순수 렌더링, 계획, 검증 로직과 OpenBao 읽기
  plugins/filter/                  얇은 필터 어댑터
  plugins/modules/o2c_http.py      HTTP 요청 목록을 일괄 처리하는 모듈
  plugins/lookup/                  OpenBao 문서를 읽는 lookup
docs/adr/0001-...                  분리 결정, 범위, 의도된 이탈, 이벤트 계약
docs/spec/openobserve_config.md    3-Way 스펙 표와 정의, 변수, 검증
docs/openbao.md                    OpenBao 입력과 AppRole 계약
docs/semaphore-setup.md            Semaphore 템플릿, 계획 확인, 복구
docs/runbooks/                     런북 링크 정책과 alerts.md 정본
schemas/openbao/                   OpenBao 문서 스키마와 대응표
openbao/                           AppRole 정책 계약과 HCL
scripts/                           품질 게이트, golden 캡처, OpenBao 검증
tests/                             pytest(순수 로직, 가짜 서버 E2E, golden)
```

## Semaphore 템플릿

| 항목 | 값 |
|---|---|
| 이름 | `[구성] 로그 플랫폼 설정 반영 (OpenObserve)` |
| 저장소 | `ansible-openobserve-config` |
| 인벤토리 | `servers` 그룹을 포함한 인벤토리 |
| Environment | 기존 `openobserve_config` AppRole 정책(`VAULT_ADDR`, `VAULT_ROLE_ID`, `VAULT_SECRET_ID`) |
| 실행 방식 | 수동 |

계획 전용 실행과 복구 절차는 [docs/semaphore-setup.md](docs/semaphore-setup.md)에 있다.
