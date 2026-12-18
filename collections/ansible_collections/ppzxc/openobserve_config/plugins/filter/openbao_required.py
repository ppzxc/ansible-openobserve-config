"""OpenBao 필수 키 필터 어댑터. 순수 로직은 module_utils/openbao_required.py에 있다."""

from __future__ import annotations

from ansible_collections.ppzxc.openobserve_config.plugins.module_utils.openbao_required import (
    FilterModule as _FilterModule,
)


class FilterModule(_FilterModule):
    """필수 키 검사 필터를 노출한다."""
