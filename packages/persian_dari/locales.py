"""Locale profiles and answer-language choice (step 2.6).

Profiles are data (``locales.json``): another language such as ``ps``, ``en`` or ``ar`` is
added by configuration. V1 ships Dari and Iranian Persian only (D-022).
"""

import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any

_PROFILE_KEYS = {"name", "direction", "answer_fallbacks"}


@dataclass(frozen=True, slots=True)
class LocaleProfile:
    code: str
    name: str
    direction: str  # "rtl" or "ltr"
    answer_fallbacks: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LocaleRegistry:
    default: str
    profiles: tuple[LocaleProfile, ...]

    def get(self, code: str) -> LocaleProfile:
        for profile in self.profiles:
            if profile.code == code:
                return profile
        raise ValueError(f"unknown locale {code!r}")

    def answer_languages(
        self, user_choice: str | None = None, tenant_default: str | None = None
    ) -> tuple[str, ...]:
        """Preferred answer language first, then fallbacks.

        An explicit user choice wins over the tenant setting, which wins over the platform
        default (Dari). The language a question is written in does not change the choice.
        """
        chosen = self.get(user_choice or tenant_default or self.default)
        return (chosen.code, *chosen.answer_fallbacks)


def parse_locales(payload: str) -> LocaleRegistry:
    data: Any = json.loads(payload)
    if not isinstance(data, dict) or set(data) != {"default", "profiles"}:
        raise ValueError("locale file needs exactly 'default' and 'profiles'")
    profiles = []
    for code, item in data["profiles"].items():
        if set(item) != _PROFILE_KEYS or item["direction"] not in {"rtl", "ltr"}:
            raise ValueError(f"invalid locale profile {code!r}")
        fallbacks = tuple(item["answer_fallbacks"])
        profiles.append(LocaleProfile(code, item["name"], item["direction"], fallbacks))
    registry = LocaleRegistry(data["default"], tuple(profiles))
    for code in (registry.default, *(c for p in profiles for c in p.answer_fallbacks)):
        registry.get(code)  # every referenced locale must exist
    return registry


@cache
def default_locales() -> LocaleRegistry:
    return parse_locales(files("persian_dari").joinpath("locales.json").read_text("utf-8"))
