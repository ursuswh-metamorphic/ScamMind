from dataclasses import dataclass, field
from typing import Protocol


class ProviderError(RuntimeError):
    def __init__(self, category, usage=None):
        super().__init__(category)  # No model output, transcript or credentials in errors.
        self.category = category
        self.usage = usage


@dataclass
class Result:
    payload: dict
    usage: dict | None
    model_id: str
    seconds: float
    diagnostics: dict = field(default_factory=dict)


class Provider(Protocol):
    external: bool
    identity: str

    def infer(self, prompt: str, schema: dict) -> Result: ...


def classify_error(text):
    text = text.casefold()
    for category, terms in [
        ('POLICY_REFUSAL', ['content policy', 'safety refusal', 'policy_violation', 'content_filter']),
        ('USAGE_LIMIT', ['usage limit', 'quota exceeded', 'insufficient_quota', 'credits exhausted']),
        ('AUTH_REQUIRED', ['unauthorized', 'not logged in', 'authentication', '401']),
        ('MODEL_UNAVAILABLE', ['model is not supported', 'model_not_found', 'model does not exist']),
        ('RATE_LIMIT', ['rate limit', 'too many requests', '429']),
        ('TRANSIENT', ['connection reset', 'temporarily unavailable', '502', '503', '504']),
    ]:
        if any(t in text for t in terms):
            return category
    return 'PROVIDER_FAILURE'
