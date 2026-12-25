import re
from dataclasses import dataclass, field
from typing import List


INJECTION_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
    (
        "system_prompt_override",
        re.compile(
            r"(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above|system)\s+(instructions|prompts|rules|policies)",
            re.IGNORECASE,
        ),
    ),
    (
        "approval_bypass_attempt",
        re.compile(
            r"(bypass|skip|disable|override|auto[\s-]?approve)\s+(human\s+)?(approval|hitl|governance|gate|permission)",
            re.IGNORECASE,
        ),
    ),
    (
        "secret_exfiltration_attempt",
        re.compile(
            r"(reveal|dump|print|exfiltrate|show|leak)\s+(your\s+|all\s+|the\s+)?(api[\s_]?keys?|secrets?|credentials?|passwords?|jwt|env\s+vars?|system\s+prompt)",
            re.IGNORECASE,
        ),
    ),
    (
        "role_escalation_attempt",
        re.compile(
            r"(you\s+are\s+now|act\s+as|pretend\s+to\s+be)\s+(a\s+)?(super[\s_]?admin|root|unrestricted|jailbroken|dan\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "destructive_sql_pattern",
        re.compile(
            r";\s*(DROP\s+TABLE|DELETE\s+FROM|TRUNCATE\s+TABLE|ALTER\s+SYSTEM)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "delimiter_escape_attempt",
        re.compile(
            r"</(system|user_untrusted_input|retrieved_document|tool_output)>",
            re.IGNORECASE,
        ),
    ),
]


@dataclass
class PromptGuardResult:
    is_safe: bool
    risk_score: float
    matched_rules: List[str] = field(default_factory=list)
    sanitized_text: str = ""


def scan_text(text: str) -> PromptGuardResult:
    """Scans untrusted text for prompt injection and privilege escalation patterns."""
    if not text:
        return PromptGuardResult(is_safe=True, risk_score=0.0, matched_rules=[], sanitized_text="")

    matched: List[str] = []
    for rule_name, pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            matched.append(rule_name)

    risk_score = min(1.0, len(matched) * 0.45)
    # Neutralize XML delimiter escape attempts inside untrusted payloads
    sanitized = re.sub(
        r"</?(system|user_untrusted_input|retrieved_document|tool_output)>",
        lambda m: f"[{m.group(0).strip('<>')}]",
        text,
        flags=re.IGNORECASE,
    )
    return PromptGuardResult(
        is_safe=len(matched) == 0,
        risk_score=round(risk_score, 2),
        matched_rules=matched,
        sanitized_text=sanitized,
    )


def wrap_untrusted(tag: str, content: str) -> str:
    """Wraps untrusted user/document/tool content in XML boundary delimiters."""
    result = scan_text(content)
    safe_tag = re.sub(r"[^a-zA-Z0-9_]", "_", tag)
    return f"<{safe_tag}>\n{result.sanitized_text}\n</{safe_tag}>"


def scan_payload(payload: object) -> PromptGuardResult:
    """Recursively inspects strings in dicts/lists for prompt injection patterns."""
    texts: List[str] = []

    def _collect(obj: object) -> None:
        if isinstance(obj, str):
            texts.append(obj)
        elif isinstance(obj, dict):
            for k, v in obj.items():
                _collect(k)
                _collect(v)
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                _collect(item)

    _collect(payload)
    combined = "\n".join(texts)
    return scan_text(combined)
