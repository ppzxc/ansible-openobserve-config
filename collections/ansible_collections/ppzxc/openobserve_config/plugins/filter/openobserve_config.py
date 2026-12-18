"""OpenObserve 설정 필터 어댑터. 순수 로직은 module_utils/openobserve_config.py에 있다."""

from __future__ import annotations

from ansible_collections.ppzxc.openobserve_config.plugins.module_utils.openobserve_config import (
    FilterModule as _FilterModule,
)


class FilterModule(_FilterModule):
    """컬렉션 필터 네임스페이스로 순수 함수를 노출한다."""
