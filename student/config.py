from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

DEFAULT_CONFIG_PATH = Path("config.yaml")
DEFAULT_ENV_PATH = Path(".env")

DEFAULT_MAX_TURNS = {
    "research": 20,
    "study": 15,
    "plan": 10,
    "career": 40,
    "idea": 15,
    "chat": 20,
}


class ConfigError(RuntimeError):
    pass


@dataclass
class PlanConfig:
    default_hours_per_week: int = 8


@dataclass
class CareerConfig:
    target_field: str = "cybersecurity"
    roles: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    resume_path: str = ""


@dataclass
class Config:
    model: str
    citation_style: str
    timezone: str
    my_email: str
    google_drive_folder_id: str
    plan: PlanConfig
    career: CareerConfig
    max_turns: dict[str, int]
    anthropic_api_key: str


def load_config(config_path: Path | None = None, env_path: Path | None = None) -> Config:
    config_path = config_path or DEFAULT_CONFIG_PATH
    env_path = env_path or DEFAULT_ENV_PATH

    load_dotenv(env_path)
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ConfigError(
            f"ANTHROPIC_API_KEY is not set. Copy .env.example to {env_path} and fill it in."
        )

    if not config_path.exists():
        raise ConfigError(
            f"{config_path} not found. Copy config.example.yaml to {config_path} and fill it in."
        )

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}

    my_email = str(raw.get("my_email", "")).strip()
    if not my_email or "@" not in my_email:
        raise ConfigError(f"{config_path}: 'my_email' must be set to a valid email address.")

    plan_raw = raw.get("plan") or {}
    career_raw = raw.get("career") or {}
    max_turns_raw = raw.get("max_turns") or {}

    max_turns = dict(DEFAULT_MAX_TURNS)
    max_turns.update(max_turns_raw)

    return Config(
        model=raw.get("model", "claude-sonnet-5"),
        citation_style=raw.get("citation_style", "APA7"),
        timezone=raw.get("timezone", "Asia/Kuala_Lumpur"),
        my_email=my_email,
        google_drive_folder_id=raw.get("google_drive_folder_id") or "",
        plan=PlanConfig(default_hours_per_week=int(plan_raw.get("default_hours_per_week", 8))),
        career=CareerConfig(
            target_field=career_raw.get("target_field", "cybersecurity"),
            roles=list(career_raw.get("roles", [])),
            locations=list(career_raw.get("locations", [])),
            resume_path=career_raw.get("resume_path", ""),
        ),
        max_turns=max_turns,
        anthropic_api_key=api_key,
    )
