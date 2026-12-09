"""Course settings for the intake exercise. Provided: do not edit.

Everything here is a fixed number from the course API contract. The judge uses its own copy of
this file, so changing a limit locally does not change what is graded.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROMPTS = ROOT / "prompts"
EVIDENCE = ROOT / "evidence"

COHORT_MODEL = "openai/gpt-5.4-nano"
MAX_INPUT_TOKENS = 2400
MAX_OUTPUT_TOKENS = 512
INPUT_USD_PER_MILLION = 0.20
OUTPUT_USD_PER_MILLION = 1.25

FROZEN_PROMPTS = ("baseline", "schema_guided")
STUDENT_PROMPT = "student_revision"
PROMPT_VERSIONS = FROZEN_PROMPTS + (STUDENT_PROMPT,)

MODES = ("replay", "live", "staff_recording", "skipped")


@dataclass(frozen=True)
class GatewaySettings:
    base_url: str
    api_key: str
    model: str


def gateway_settings() -> GatewaySettings:
    """Read the live gateway settings from the environment (or a local .env file).

    The course team announces the values separately. Nothing here is needed in replay mode.
    """
    env = dict(os.environ)
    dotenv = ROOT / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() and not key.strip().startswith("#"):
                env.setdefault(key.strip(), value.strip())
    missing = [k for k in ("COURSE_API_BASE_URL", "COURSE_API_KEY", "COURSE_MODEL") if not env.get(k)]
    if missing:
        raise RuntimeError(f"live mode needs these settings: {', '.join(missing)} (see .env.example)")
    return GatewaySettings(env["COURSE_API_BASE_URL"].rstrip("/"), env["COURSE_API_KEY"], env["COURSE_MODEL"])
