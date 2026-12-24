import pytest

from app import payment_client


def test_key_is_read_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PAYMENT_API_KEY", "value-set-by-the-test")
    assert payment_client.payment_api_key() == "value-set-by-the-test"


def test_missing_key_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PAYMENT_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        payment_client.payment_api_key()
