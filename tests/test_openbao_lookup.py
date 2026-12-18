"""OpenBao 읽기 lookup·module_utils 계약(Spec #1 / Ticket-1)."""

from __future__ import annotations

import pytest
from ansible_collections.ppzxc.openobserve_config.plugins.module_utils.openbao import OpenBaoError, Reader
from openbao_fake import FakeOpenBao


def _reader(url: str, token: str = "") -> Reader:
    return Reader(
        {"addr": url, "namespace": "infra"},
        token=token,
        env={"VAULT_ROLE_ID": "fake-role", "VAULT_SECRET_ID": "fake-secret"},
    )


def test_reader_reads_a_document_and_sends_a_namespace_header():
    with FakeOpenBao(namespace="infra", approle=True) as fake:
        fake.set("secrets", "services/openobserve/admin", {"username": "cfg@example.com", "password": "secret-value"})
        reader = _reader(fake.url)
        doc = reader.read("secrets/services/openobserve/admin")
        assert doc == {"username": "cfg@example.com", "password": "secret-value"}
        assert reader.read("secrets/services/openobserve/admin") is not doc  # 사본을 돌려준다
        assert len(fake.logins()) == 1
        assert all(r.namespace == "infra" for r in fake.reads())


def test_reader_distinguishes_missing_optional_required_forbidden_and_connection_failures():
    with FakeOpenBao(namespace="infra", approle=True) as fake:
        reader = _reader(fake.url)
        assert reader.read("inventory/config/openobserve_config", required=False) == {}
        with pytest.raises(OpenBaoError) as missing:
            reader.read("inventory/config/openobserve_config")
        assert missing.value.status == 404 and "inventory/config/openobserve_config" in str(missing.value)
        fake.deny("secrets", "services/openobserve/admin")
        with pytest.raises(OpenBaoError) as denied:
            _reader(fake.url).read("secrets/services/openobserve/admin")
        assert denied.value.status == 403 and "services/openobserve/admin" in str(denied.value)
    with pytest.raises(OpenBaoError) as down:
        _reader("http://127.0.0.1:9").read("inventory/services/openobserve")
    assert "접속 실패" in str(down.value) and "secret" not in str(down.value).lower()


def test_reader_rejects_credentials_in_the_config_block_without_printing_values():
    with pytest.raises(OpenBaoError) as exc:
        Reader({"addr": "http://127.0.0.1:9", "role_id": "LEAK-ROLE"}, env={})
    assert "role_id" in str(exc.value) and "LEAK-ROLE" not in str(exc.value)
