"""From one user message to a typed intake outcome."""

from __future__ import annotations

from .config import MAX_INPUT_TOKENS
from .schema import ContextLimitExceeded, IntakeOutcome, IntakeRecord, IntakeRejected, ModelIntake, PromptBuild


def parse_model_output(text: str | None) -> ModelIntake | IntakeRejected:
    """Raw model text -> ModelIntake, or a typed rejection. Never raises."""
    # TODO: implement
    raise NotImplementedError


def validate_intake(parsed: ModelIntake, message: str) -> IntakeRecord:
    """Accept only what the message itself supports, then derive missing_fields in code."""
    # TODO: implement
    raise NotImplementedError


def build_prompt(system_prompt: str, message: str, history: list[dict] | tuple = (),
                 max_input_tokens: int = MAX_INPUT_TOKENS) -> PromptBuild | ContextLimitExceeded:
    """System prompt + the most recent history that fits + the user message, within the budget."""
    # TODO: implement
    raise NotImplementedError


def run_intake(client, system_prompt: str, message: str, *, case_id: str, prompt_version: str,
               history: list[dict] | tuple = ()) -> tuple[IntakeOutcome, object | None]:
    """Build the prompt, call the model once and turn the answer into an outcome."""
    # TODO: implement
    raise NotImplementedError
