import socket

import pytest
from fastapi import HTTPException

from app.routes import diagnostics


@pytest.mark.parametrize(
    "host",
    [
        "example.com; cat /etc/passwd",
        "$(id)",
        "example.com",
        "",
        "10.0.0.5",
        "127.0.0.1",
        "169.254.169.254",
    ],
)
def test_rejects_anything_but_a_public_ip_address(host: str) -> None:
    with pytest.raises(HTTPException) as error:
        diagnostics.reachable(host)
    assert error.value.status_code == 422


class _FakeConnection:
    def __enter__(self) -> "_FakeConnection":
        return self

    def __exit__(self, *_: object) -> None:
        return None


def test_reports_reachable_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "create_connection", lambda *_, **__: _FakeConnection())
    assert diagnostics.reachable("93.184.216.34") == {"host": "93.184.216.34", "reachable": True}


def test_reports_unreachable_host(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_: object, **__: object) -> None:
        raise OSError("connection refused")

    monkeypatch.setattr(socket, "create_connection", refuse)
    assert diagnostics.reachable("93.184.216.34") == {"host": "93.184.216.34", "reachable": False}
