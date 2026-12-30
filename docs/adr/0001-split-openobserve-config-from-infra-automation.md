---
status: accepted
date: 2026-12-18
---

# 1. infra-automation에서 OpenObserve 설정 as code를 분리한다

OpenObserve 설정 as code(`roles/openobserve_config`, `playbooks/openobserve_config.yml`)는 프로비저닝·백업·감사와
같은 저장소 `infra-automation`에 있었다. 알림 하나, VRL 한 줄을 고쳐도 저장소 전체 검증을 돌려야 하고 변경 범위와
소유권이 불분명하다. 그래서 OpenObserve 설정 as code만 `ppzxc/ansible-openobserve-config` 공개 저장소로 옮긴다.
원본 기준 커밋은 `d0a9088e739f959d867f15377521bd55a7a8410e`이고, 추적은 스펙 #1과 티켓 #2~#12다.

## 결정

1. **양식과 구조.** `ansible-creator init playbook` 양식과 인접 컬렉션 `ppzxc.openobserve_config`를 쓴다. 롤은
   컬렉션 안에 두고 filter·module·lookup은 컬렉션 FQCN으로 부른다. 렌더링·계획·검증·검증 로직은
   `plugins/module_utils/`의 순수 Python이고 filter·module은 얇은 어댑터다.
2. **로컬 우선.** `openobserve_config_openbao` 블록이 없으면 로컬 인벤토리 변수와 환경 변수 자격증명으로 동작한다.
   블록이 있으면 기존 OpenBao 문서 경로를 읽고 경로 매핑을 `docs`로 덮어쓸 수 있다. 인증은 환경 변수로만 받고
   플레이당 한 번 로그인한다.
3. **이력·공개 규칙.** 이력은 새로 시작하고 첫 커밋 메시지에 원본 기준 커밋 `d0a9088`을 남긴다. 실제 IP·호스트명·
   관리번호·주소·별칭·토큰·점검 결과는 코드·문서·fixture에 쓰지 않고 RFC 5737·`example.com`/`.test`·가명 관리번호만
   쓴다.
4. **품질 게이트.** vulnerability 양식의 lefthook(`secret-scan`, 인프라 상세 검사, 3-Way Spec, ruff, mypy,
   ansible-lint, 빠른 pytest)과 PR 전체 pytest를 쓴다. `scripts/validate_specs.py`가
   문서 표 ↔ `[O2C-NNN]` 태스크 ↔ `@pytest.mark.spec` 검증을 1:1로 확인한다.
5. **원본 동결·병행 대조.** 전환·대조가 끝날 때까지 `infra-automation`의 OpenObserve 기능은 바꾸지 않는다.
   같은 날 기존/새 Semaphore 템플릿을 계획 전용으로 실행해 결과를 대조하고, 실제 반영·재실행 변경 0건을 확인한
   뒤에만 원본을 삭제한다. 절차는 [docs/semaphore-setup.md](../semaphore-setup.md)에 있다.
6. **다른 저장소 이벤트 계약 보존.** 알림 이름·스트림·이벤트 필드 계약은 `ansible-provisioning`,
   `ansible-log-review`, `ansible-vulnerability`와 그대로 유지한다. `backup_logs`의 `host`·`job`·`command`·`success`,
   `job=maintenance` 고정 표(`ansible-provisioning#14`), Host Agents의 `host_status_logs`(RAID·시각 동기)와
   `agents.otel.app_telemetry`, 스위치·FortiGate syslog 필드는 바꾸지 않는다.

2026-12-30에 전환과 원본 삭제를 마쳐 5번의 동결은 끝났다. OpenBao AppRole·정책·스키마의 정본은 infra-automation에 남긴다
(이 저장소에는 적용 도구가 없다).

## 의도된 이탈

- **기본값의 실제 장비 목록 제거.** 원본 `o2c_switch_syslog_roster` 기본값에 있던 확인된 장비 관리번호를
  `[]`로 바꾸고 `inventory/config/openobserve_config`의 `switch_syslog_roster`(또는 인벤토리 변수)로 받는다.
  `golden`은 가명 로스터를 명시 입력해 캡처했다.
- **OpenBao 읽기 코드.** infra-automation의 역할 전용 lookup 대신 vulnerability의 컬렉션 module_utils/lookup
  구조를 복사해 `ppzxc.openobserve_config.openbao_doc`으로 부른다. 문서 경로·필수 키·AppRole 정책은 병행 기간에
  기존과 같다(`docs/openbao.md`).
- **경로와 이름.** `roles/openobserve_config` → 컬렉션 롤, `library/o2c_http.py` → 컬렉션 모듈
  `ppzxc.openobserve_config.o2c_http`, filter → 컬렉션 필터 FQCN으로 바꾼다.
- **런북 정본과 링크.** 런북 정본은 이 저장소의 `docs/runbooks/alerts.md`이고 `o2c_runbook_base` 기본값도 이 파일을
  가리킨다([docs/runbooks/README.md](../runbooks/README.md)). `golden`은 원본 URL을 명시 입력해 비교한다.
- **원본에 없는 알림.** `infra-certwarden-cycle-failure`를 추가했다. golden 비교에서 제외한다.
- **원본과 조건이 다른 알림.** `infra-switch-interface-out-errors`는 물리 포트만 보고 queue drop만 늘어난 포트를
  제외한다(#17). golden 비교에서 제외한다.
- **범위 밖.** OpenObserve 서버 설치·업그레이드·스토리지·보존 설정 자체와 Host Agents 수집기 설정,
  `monitoring`의 OpenObserve 생존 타이머(health watch)는 이 저장소로 옮기지 않는다.

## 표준 알림 계약

| 등급 | 의미 | 예 |
|---|---|---|
| P1 긴급 | 즉시 대응이 필요한 사고 | root 외부 로그인, 디스크·메모리 임계, 보안 서비스 중지 |
| P2 경고 | 확인 후 대응 | SSH 실패 급증, 장비 변경, 백업 실패·누락, RAID 이상 |
| P3 주의 | 일일·정기 보고 또는 낮은 등급 | 승인 시간 내 변경, 프로비저닝 변경 후보, 일일 보고 |
| TEST | 통지 경로 자가 시험 | `infra-alert-selftest` |

모든 관리 알림은 심각도·제목·현상·영향·조치·런북·대상 행 템플릿을 갖고, 알림별 발화·비발화 fixture가 있어야 한다.
`alert_fixtures.yml`에 fixture가 없는 알림은 테스트가 검출한다. 미실행 호스트를 알리는 알림은 두지 않는다.

### 2.7 다른 저장소 계약

- `ansible-provisioning`: `backup_logs`의 `host` 필드와 `job=backup`/`job=maintenance`, `command=check`, `success`,
  `ansible-provisioning#14`의 `job=maintenance` 고정 표. Host Agents 수집기는 `host_status_logs`(RAID·시각 동기)와
  Asset 문서의 `agents.otel.app_telemetry` 스위치를 만든다.
- `ansible-log-review`: `security_logs`·`system_logs`·`app_logs`·`backup_logs` 스트림 이름과
  `event_action`·`event_outcome`·`user_name`·`source_address`·`service_name`·`host_name`·`body` 등 해석 필드.
- `ansible-vulnerability`: 스위치 syslog `system_logs`의 `device_name`·`device_id`·`event_name`·`log_syslog_severity_code`,
  FortiGate syslog `security_logs`의 `device_name`·`device_id`·`fortigate_*`·`event_*` 계약.

## 결과

- 이 저장소의 테스트와 golden(`tests/golden/`, 원본 `d0a9088`)이 이전 결과를 기계적으로 고정한다.
- 전환 전까지 두 저장소의 OpenObserve 설정은 같은 서버 상태를 가리키며, 병행 대조에서 계획 목록이 같아야 한다.
- 전환 뒤 infra-automation의 원본 롤·필터·테스트·문서·중복 정책을 제거한다.
