import pytest

from rag.audit import ACTION_PATTERN, MAX_STRING, redact


def test_sensitive_values_are_never_kept() -> None:
    result = redact(
        {
            "user": "bob",
            "password": "hunter2",
            "Authorization": "Bearer abc",
            "api_key": "k",
            "nested": {"refresh_token": "t", "ok": 1},
            "items": [{"secret_value": "s", "name": "n"}],
        }
    )
    assert result["user"] == "bob"
    assert result["password"] == result["Authorization"] == result["api_key"] == "***"
    assert result["nested"] == {"refresh_token": "***", "ok": 1}
    assert result["items"] == [{"secret_value": "***", "name": "n"}]
    assert "hunter2" not in str(result)


def test_long_strings_are_truncated() -> None:
    result = redact({"note": "x" * (MAX_STRING + 50)})
    assert len(result["note"]) < MAX_STRING + 30
    assert result["note"].endswith("[truncated]")


def test_redaction_does_not_modify_its_input() -> None:
    original = {"password": "p", "list": [1, 2]}
    redact(original)
    assert original == {"password": "p", "list": [1, 2]}


@pytest.mark.parametrize("action", ["auth.failed", "document.upload", "access.denied", "a.b.c"])
def test_valid_action_names(action: str) -> None:
    assert ACTION_PATTERN.fullmatch(action)


@pytest.mark.parametrize(
    "action", ["", "login", "Auth.failed", "auth.", ".x", "auth failed", "a.b-c"]
)
def test_invalid_action_names(action: str) -> None:
    assert not ACTION_PATTERN.fullmatch(action)
