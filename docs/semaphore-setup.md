# Semaphore 템플릿 설정과 전환 절차

## 템플릿

| 항목 | 값 |
|---|---|
| Name | `[구성] 로그 플랫폼 설정 반영 (OpenObserve)` |
| Repository | `ansible-openobserve-config` (브랜치 `main`) |
| Playbook | `playbooks/openobserve_config.yml` |
| Inventory | 운영 인벤토리(수집 로스터를 만들려면 `servers` 그룹이 있어야 한다) |
| Environment | `openobserve_config` |
| CLI args | 없음(수동 실행). 계획 확인은 템플릿 실행 변수에 `{"o2c_plan_only": true}`를 넣는다 |
| 실행 방식 | 수동 |
| Limit | 비움(localhost에서 실행되고 인벤토리의 `servers` 그룹을 읽는다) |

| Template | Playbook | Repository | Environment | 실행 | 대상 |
|---|---|---|---|---|---|
| [구성] 로그 플랫폼 설정 반영 (OpenObserve) | `playbooks/openobserve_config.yml` | `ansible-openobserve-config` | `openobserve_config` | 수동 | localhost. 수집 로스터를 만들려고 `servers` 인벤토리를 읽는다 |

## Environment

`openobserve_config` Environment에는 OpenBao AppRole 인증 환경 변수만 둔다.

| 변수 | 필수 | 설명 |
|---|---|---|
| `VAULT_ADDR` | 예 | OpenBao 주소 |
| `VAULT_ROLE_ID` | 예 | 기존 `openobserve_config` AppRole role id |
| `VAULT_SECRET_ID` | 예 | AppRole secret id |

평문 토큰(`VAULT_TOKEN`)은 넣지 않는다. AppRole 이름·정책(`inventory-base`, `inventory-assets`,
`openobserve-admin`, `openobserve-ingest`, `alert-notify`, `config-openobserve-config`)과 읽는 문서 경로는
`infra-automation`이 정본이다. 읽기 계약은 [docs/openbao.md](openbao.md)에 있다. `openbao/roles.yml`과
`openbao/policies/`는 이 저장소가 읽는 범위의 사본이다. 인증 값·비밀 문서 값은 저장소·Survey 변수에 쓰지 않는다.

로컬 모드(OpenBao 없이 실행)는 인벤토리 변수 `openobserve_url`·`openobserve_org`·`openobserve_ca_file`·
`openobserve_config`·`openobserve_assets`·`openobserve_endpoints`와 환경 변수
`OPENOBSERVE_ADMIN_USERNAME`·`OPENOBSERVE_ADMIN_PASSWORD`·`OPENOBSERVE_INGEST_USERNAME`·`OPENOBSERVE_INGEST_PASSWORD`·
`ALERT_NOTIFY_URL`을 쓴다. 운영 Environment에는 OpenBao 자격만 둔다.

## 인벤토리와 로스터

수집 로스터는 `servers`에서 `host_agents_excluded`와 `host_agents_backup_only`를 뺀 호스트이고, 유지보수 로스터는
`servers`에서 `host_agents_excluded`만 뺀 호스트다. 호스트 편입·폐기 시 인벤토리를 바꾼 뒤 이 템플릿을 다시 실행한다.
호스트별 `agents.otel.app_telemetry` 스위치(OpenBao `inventory/assets/<ns>`)와 Endpoint ssh 주소도 다시 읽는다.
스위치 syslog 수신 중단 로스터는 `inventory/config/openobserve_config`의 `switch_syslog_roster` 또는 인벤토리 변수
`o2c_switch_syslog_roster`로 지정한다(기본은 비어 있어 감시하지 않는다). 계획 정지 예외(`silent_host_exceptions`)는
만료일이 필수이고 만료된 항목은 자동으로 무시된다.

## 실행 전 확인

0. **현재 설정 스냅샷(선택)**: 실제 반영 전에 현재 OpenObserve 설정을 읽기 전용으로 저장하려면 컨트롤러에서
   `OPENOBSERVE_URL`·`OPENOBSERVE_ADMIN_USERNAME`·`OPENOBSERVE_ADMIN_PASSWORD` 환경 변수를 주고
   `uv run python scripts/o2c_snapshot.py --output /path/to/snapshot.json`을 실행한다. 기본값은 destination의 URL·헤더를
   가리고 파일을 `0600`으로 쓴다. 쓰기 요청은 하지 않는다.
1. **계획 전용(Semaphore 수동 실행)**: 템플릿 실행 변수에 `{"o2c_plan_only": true}`를 넣어 실행한다.
   OpenObserve를 읽고 계획(`O2C-013`)과 관리 밖 `infra-` 알림 목록만 출력하고 `plan only: no changes were made`로
   정상 종료한다. 쓰기·합성 레코드 주입·검증은 하지 않는다.
2. 출력에서 `delete alert`가 의도한 폐기 목록(`o2c_retired_alerts`)뿐인지, `recreate alert ... (stream changed)`가
   의도한 알림인지 확인한다. 관리 밖 `infra-` 알림은 지우지 않고 이름만 표시된다.
3. `--check`(CLI args에 `--check` 추가)도 같은 읽기·계획만 하고 쓰지 않는다.

## 병행 대조와 전환 순서

전환과 원본 삭제를 마쳤다(2026-12-30). 아래는 수행한 절차의 기록이다.

1. OpenBao AppRole 정책이 새 저장소가 읽는 문서 경로와 같은지 비교한다. 부족한 읽기 경로만 보완하고 불필요한
   권한은 늘리지 않는다. 인증 값은 새 저장소 전용 Environment에 `VAULT_ADDR`·`VAULT_ROLE_ID`·`VAULT_SECRET_ID`만
   등록한다.
2. Semaphore에 이 템플릿을 만든다. 처음에는 스케줄 없이 수동 실행으로 둔다.
3. 같은 날 기존 템플릿과 새 템플릿을 각각 `--check` 또는 `o2c_plan_only=true`로 실행해 계획 목록(객체 이름·생성/수정/
   삭제/recreate)을 대조한다. 차이가 있으면 원인을 해소하고 이슈에는 일반화한 결과만 남긴다(실제 주소·이름·토큰·
   운영 결과는 쓰지 않는다).
4. 계획이 같으면 새 템플릿으로 실제 반영 1회를 실행하고, 이어서 한 번 더 실행해 변경 0건(`changed=0`)과 알림 검증
   통과를 확인한다. 통지 경로까지 확인하려면 `o2c_verify_notify=true`를 한 번 사용한다.
5. 기존 예약 템플릿의 스케줄을 끄고 새 템플릿으로 예약(수동 실행 또는 기존과 같은 주기)을 옮긴다. 새 템플릿 이름은
   기존 템플릿과 다르므로 운영 문서·런북·Semaphore 안내를 새 저장소를 가리키게 갱신한다.
6. 인프라 세부 대조가 끝나면 `infra-automation`에서 `playbooks/openobserve_config.yml`,
   `roles/openobserve_config/`, `filter_plugins/openobserve_config.py`, 관련 테스트·fixture·문서(또는 이전 표시),
   README·ADR-0018·CONTEXT.md·docs/INDEX.md를 갱신한다. OpenBao 정책·스키마는 정본이므로 남긴다.
7. 공개 저장소에 주소·관리번호·토큰·운영 결과가 남지 않았는지 최종 확인한다.

## 장애 시 복구

- `--check`/`o2c_plan_only`는 아무것도 쓰지 않으므로 반복 실행해도 안전하다.
- 실제 반영 중 실패하면 원인을 해결한 뒤 같은 템플릿을 다시 실행한다. 서버와 다른 객체만 다시 계획된다.
- 스트림이 바뀐 알림은 같은 계획에서 DELETE 뒤 POST로 재생성된다. DELETE 뒤 POST가 실패하면 해당 알림이 서버에
  없는 상태이므로 원인 해결 뒤 재실행해 복구한다.
- 반영 뒤 알림 정의에 문제가 있으면 이 저장소에서 원인 커밋을 revert해 병합하고, 계획 전용 실행으로 차이를 확인한 뒤
  다시 반영한다. 역할은 `o2c_retired_alerts`에 적은 알림만 지우므로, 원인 커밋이 추가했거나 새 이름을 붙인 알림은 그 목록에
  더한다. 기존 infra-automation 템플릿과 플레이북은 삭제했다.
