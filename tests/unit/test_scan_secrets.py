import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import scan_secrets  # noqa: E402


def labels(text: str) -> list[str]:
    return [f.split(": ", 1)[1] for f in scan_secrets.scan_text("f.txt", text)]


def test_known_key_formats_are_found() -> None:
    fake_google = "AIza" + "A" * 35
    fake_groq = "gsk_" + "b" * 40
    fake_jwt = "eyJ" + "a" * 20 + ".eyJ" + "b" * 20 + "." + "c" * 20
    private = "-----BEGIN " + "RSA PRIVATE KEY-----"
    assert labels(f"key={fake_google}") == ["Google API key"]
    assert labels(fake_groq) == ["Groq API key"]
    assert labels(fake_jwt) == ["JWT"]
    assert labels(private) == ["private key"]


def test_ordinary_text_and_placeholders_are_not_flagged() -> None:
    assert labels("DATABASE_URL=postgresql://user:password@host/db") == []
    assert labels("AUTH_DEV_SECRET=") == []
    assert labels("sb_publishable_xxxx and AIza_short") == []


def test_the_repository_itself_is_clean() -> None:
    assert scan_secrets.main() == 0
