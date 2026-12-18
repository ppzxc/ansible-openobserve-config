# OpenObserve Config 용어

**VRL ingest function**: OpenObserve가 로그 레코드에 의미 필드를 더하는 Vector Remap Language 프로그램. 이 저장소는 `security_semantics`, `fortigate_semantics`, `switch_syslog_semantics` 3개를 관리한다.

**파이프라인**: 소스 스트림의 레코드를 함수에 통과시키는 OpenObserve 설정. `security_logs`는 `security_semantics`→`fortigate_semantics`, `system_logs`는 `switch_syslog_semantics`를 거친다.

**통지 대상(destination)**: 알림을 보내는 템플릿·webhook 조합. 기본은 평문 webhook `infra-automation-plain` 하나이고 `o2c_p1_destination`을 주면 P1 알림만 그 대상으로 보낸다.

**알림 검증(alert verification)**: 반영 뒤 합성 레코드를 검증 전용 스트림(`<스트림>_alert_verify`)에 넣고 알림 SQL을 다시 실행해 발화·비발화 fixture 기대와 비교하는 단계(`O2C-030`~`O2C-036`).

**자가 시험 알림(selftest)**: 상설 알림 `infra-alert-selftest`. `o2c_verify_notify=true`일 때 시험 레코드 1건을 주입해 통지 경로를 확인한다.

**로스터(roster)**: 알림 대상 호스트·장비 목록. 수집 로스터는 `servers`에서 `host_agents_excluded`와 `host_agents_backup_only`를 뺀 것이고, 유지보수 로스터는 `host_agents_excluded`만 뺀 것이다. 계획 정지 예외는 만료일이 필수다.

**계획 전용(plan only)**: `o2c_plan_only=true`로 OpenObserve를 읽고 계획만 출력한 뒤 쓰기·주입·검증 없이 정상 종료하는 실행. `--check`는 읽기·계획 출력만 하고 쓰기 없는 점검 모드다.

**렌더링 덤프(o2c_render_dump)**: 테스트용으로 비밀이 아닌 원하는 객체를 0600 JSON 파일에 쓰고 OpenObserve를 읽기 전에 종료하는 실행(`O2C-008`·`O2C-009`).

**골든(golden)**: 원본 기준 커밋 `d0a9088`에서 고정 입력으로 만든 렌더링 결과와 VRL 샘플. `tests/golden/`에 있고 캡처 스크립트로 다시 뜬다.

**OpenBao 모드 / 로컬 모드**: `openobserve_config_openbao` 블록이 있으면 OpenBao 문서를 읽고, 없으면 인벤토리 변수와 환경 변수 자격증명으로 동작한다.
