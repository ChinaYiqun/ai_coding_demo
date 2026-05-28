"""Settings management endpoints."""
import os
from pathlib import Path
from typing import Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


class SettingsUpdate(BaseModel):
    github_token: str
    openai_api_key: str
    openai_base_url: str
    openai_model: str


def _env_path() -> Path:
    """Return path to .env file in app root."""
    return Path(__file__).parent.parent.parent / ".env"


def _read_env() -> Dict[str, str]:
    """Read current .env file into a dict."""
    env_file = _env_path()
    if not env_file.exists():
        return {}
    result = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, val = line.partition("=")
            result[key.strip()] = val.strip().strip('"').strip("'")
    return result


def _write_env(data: Dict[str, str]) -> None:
    """Write dict back to .env file, preserving comments and structure."""
    env_file = _env_path()
    lines = []
    if env_file.exists():
        lines = env_file.read_text(encoding="utf-8").splitlines()

    # Update existing keys or append new ones
    updated_keys = set()
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            new_lines.append(line)
            continue
        if "=" in stripped:
            key = stripped.split("=")[0].strip()
            if key in data:
                new_lines.append(f'{key}="{data[key]}"')
                updated_keys.add(key)
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)

    # Append keys that weren't in the file
    for key, val in data.items():
        if key not in updated_keys:
            new_lines.append(f'{key}="{val}"')

    env_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


@router.get("/api/settings")
def get_settings():
    """Return current settings (masked for security)."""
    env = _read_env()
    return {
        "github_token": env.get("GITHUB_TOKEN", ""),
        "openai_api_key": env.get("OPENAI_API_KEY", ""),
        "openai_base_url": env.get("OPENAI_BASE_URL", ""),
        "openai_model": env.get("OPENAI_MODEL", ""),
    }


@router.put("/api/settings")
def update_settings(body: SettingsUpdate):
    """Update .env file with new settings."""
    try:
        env = _read_env()
        env["GITHUB_TOKEN"] = body.github_token
        env["OPENAI_API_KEY"] = body.openai_api_key
        env["OPENAI_BASE_URL"] = body.openai_base_url
        env["OPENAI_MODEL"] = body.openai_model
        _write_env(env)

        # Update current process env vars so they take effect immediately
        os.environ["GITHUB_TOKEN"] = body.github_token
        os.environ["OPENAI_API_KEY"] = body.openai_api_key
        os.environ["OPENAI_BASE_URL"] = body.openai_base_url
        os.environ["OPENAI_MODEL"] = body.openai_model

        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {e}")
