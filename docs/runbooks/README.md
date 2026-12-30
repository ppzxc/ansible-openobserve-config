# Runbook 링크 정책

알림 런북의 정본은 이 저장소의 [alerts.md](alerts.md)다. 알림의 `runbook` 링크 베이스는 역할 변수 `o2c_runbook_base`이고
기본값은 `https://github.com/ppzxc/ansible-openobserve-config/blob/main/docs/runbooks/alerts.md`다. 알림 정의는 URL을
직접 쓰지 않고 `{{ o2c_runbook_base }}#<앵커>`로 쓴다.

알림을 추가하거나 조건을 바꾸면 같은 PR에서 `alerts.md`의 해당 절을 고친다. 테스트가 알림마다 런북 앵커가 있는지
확인한다.

`infra-automation`의 `docs/runbooks/alerts.md`는 본문과 앵커를 남기고 맨 위에 이 문서를 가리키는 안내를 둔다. 이미 보낸 통지의 링크가 그 URL을
가리키므로 파일은 지우지 않는다.
