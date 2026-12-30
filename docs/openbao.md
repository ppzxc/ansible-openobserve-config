# OpenBao 입력 계약

이 저장소는 OpenBao를 **읽기 전용**으로만 쓴다. 인증 값은 Git·인벤토리에 두지 않고 Semaphore Environment의
`VAULT_ADDR`·`VAULT_ROLE_ID`·`VAULT_SECRET_ID` 환경 변수로만 받는다. AppRole·정책·스키마의 정본은 infra-automation이며,
그곳의 `openobserve_config` AppRole과 같은 이름·같은 정책(`inventory-base`, `inventory-assets`,
`openobserve-admin`, `openobserve-ingest`, `alert-notify`, `config-openobserve-config`)·같은 문서 경로를 쓴다.

## 읽는 문서

| 문서 경로 | 필수 키 | 용도 |
|---|---|---|
| `inventory/services/openobserve` | `url`(선택 `org`, `ca_file`) | OpenObserve 주소 |
| `secrets/services/openobserve/admin` | `username`, `password` | 설정 API 계정 |
| `secrets/services/openobserve/ingest` | `username`, `password` | 검증용 합성 레코드 주입 계정 |
| `secrets/services/alert/notify` | `url`(선택 `token`, `auth_header`) | 통지 webhook |
| `inventory/config/openobserve_config` | 없음(선택 문서, 404는 빈 맵) | 로스터·제외·임계 덮어쓰기·정상 출처·장비 별칭 |
| `inventory/assets/<ns>` | 없음(선택, 404는 빈 맵) | `agents.otel.app_telemetry` 스위치 |
| `inventory/assets/<ns>/endpoints` | 없음(선택, 404는 빈 맵) | 행 표시 주소(`ssh.address`) |

- 필수 문서 누락·403·연결 오류는 OpenObserve 요청을 하나도 보내기 전에 실패한다. 오류 메시지에는 문서 경로·키 이름·HTTP 상태만 있고 비밀 값은 없다.
- 문서 경로 매핑은 인벤토리의 `openobserve_config_openbao.docs` 블록으로 덮어쓸 수 있다(예: `openobserve_service`, `openobserve_admin`, `openobserve_ingest`, `alert`, `openobserve_config`, `assets_prefix`).
- `inventory/config/openobserve_config` 스키마는 `schemas/openbao/inventory/config/openobserve_config.schema.json`이고, 역할 선언 `openobserve_config_openbao_required`(역할 `vars/main.yml`)와 테스트가 같은 정합성을 검사한다.
- 로컬 모드에서는 OpenBao 없이 인벤토리 변수 `openobserve_url`·`openobserve_org`·`openobserve_ca_file`·`openobserve_config`·`openobserve_assets`·`openobserve_endpoints`와 환경 변수 `OPENOBSERVE_ADMIN_USERNAME`·`OPENOBSERVE_ADMIN_PASSWORD`·`OPENOBSERVE_INGEST_USERNAME`·`OPENOBSERVE_INGEST_PASSWORD`·`ALERT_NOTIFY_URL`(선택 `ALERT_NOTIFY_TOKEN`·`ALERT_NOTIFY_AUTH_HEADER`)을 쓴다.
