# Security Policy

## Supported versions

보안 수정은 기본 브랜치 `main`의 최신 릴리스에 적용한다.

## Reporting a vulnerability

비공개 취약점은 공개 이슈에 세부 재현·토큰·운영 주소를 쓰지 말고 GitHub Security Advisory(Private vulnerability reporting)로 제보한다.
가능하면 영향 범위, 재현 절차, 관련 파일·버전, 민감 정보가 제거된 로그를 함께 적는다. 공개 이슈에는 일반화한 요약만 남긴다.

## Secret handling

- 자격증명·토큰·webhook URL·개인키는 커밋·인벤토리·로그·팩트 캐시에 남기지 않는다.
- OpenBao 인증은 AppRole 환경 변수(`VAULT_ADDR`, `VAULT_ROLE_ID`, `VAULT_SECRET_ID`)로만 받는다.
- API를 호출하는 Ansible 태스크는 `no_log: true`, 자격증명 사실은 `cacheable: false`를 유지한다.
- 유출이 의심되면 먼저 자격증명을 회전하고, git 이력 정리와 영향 범위 확인을 별도로 진행한다.
