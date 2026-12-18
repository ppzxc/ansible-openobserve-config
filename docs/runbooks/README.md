# Runbook 링크 정책

알림의 `runbook` 링크 베이스는 역할 변수 `o2c_runbook_base`이고 기본값은 기존
`https://github.com/ppzxc/infra-automation/blob/main/docs/runbooks/alerts.md`다. 병행 기간에 기존 통지와
운영 문서 링크를 깨지 않기 위해 새 저장소로 기본값을 바꾸지 않는다.

이 저장소는 테스트와 리뷰를 위해 같은 내용의 `docs/runbooks/alerts.md` 사본을 둔다. 새 저장소에서 관리하는 범위는
알림 이름·런북 앵커 일치 검증과 OpenObserve 알림 절차의 갱신이며, 운영 런북 정본을 옮기는 전환은 별도 작업으로
`infra-automation` 링크를 새 위치로 리다이렉트한 뒤 결정한다. 링크를 바꾸기 전까지 기존 URL은 그대로 유효해야 한다.
