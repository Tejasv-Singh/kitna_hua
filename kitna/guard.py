"""Stops secrets from reaching GitHub.

The API key and the name of an unreleased model belong in .env, which git ignores. This looks for both
in every other file. Run it before you push:  python -m kitna.guard
"""
import os
import pathlib
import sys

from dotenv import dotenv_values

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC_MODELS = {"bulbul:v3", "bulbul:v4-flash"}
SKIP = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules", ".vercel"}


def leaks(root=ROOT):
    env = {**dotenv_values(root / ".env"), **{k: os.environ[k] for k in ("SARVAM_API_KEY", "TTS_MODEL") if k in os.environ}}
    secrets = {}
    if len(env.get("SARVAM_API_KEY") or "") >= 8:
        secrets["your Sarvam API key"] = env["SARVAM_API_KEY"].encode()
    if (env.get("TTS_MODEL") or "bulbul:v3") not in PUBLIC_MODELS:
        secrets["the preview model's name"] = env["TTS_MODEL"].encode()
    found = []
    for path in root.rglob("*"):
        if path.name.startswith(".env") and path.name != ".env.example":
            continue
        if SKIP & set(path.relative_to(root).parts) or not path.is_file():
            continue
        data = path.read_bytes()
        found += [f"{what} is in {path.relative_to(root)}" for what, value in secrets.items() if value in data]
    return found


if __name__ == "__main__":
    problems = leaks()
    print("\n".join(["Do not push yet:"] + problems) if problems else "Clean. No key or preview model name in the files.")
    sys.exit(bool(problems))
