import json
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.security import decrypt_secret
from app.core.exceptions import ProviderNotConfiguredException
from app.models.tool import IntegrationConnection
from app.models.monitoring import LLMUsageLog
from app.services.quota_service import QuotaService


# Approximate USD per 1K tokens for transparent cost accounting
MODEL_PRICING_PER_1K: Dict[str, tuple[float, float]] = {
    "gpt-4o": (0.0025, 0.010),
    "gpt-4o-mini": (0.00015, 0.0006),
    "gpt-4.1": (0.002, 0.008),
    "gpt-4.1-mini": (0.0004, 0.0016),
    "claude-3-5-sonnet-20241022": (0.003, 0.015),
    "claude-3-5-haiku-20241022": (0.0008, 0.004),
    "llama-3.3-70b-versatile": (0.00059, 0.00079),
    "llama-3.1-8b-instant": (0.00005, 0.00008),
    "openai/gpt-oss-120b": (0.00015, 0.0006),
    "qwen/qwen3.8-27b": (0.00015, 0.0006),
    "ollama": (0.0, 0.0),
}


def estimate_cost_usd(model_name: str, prompt_tokens: int, completion_tokens: int) -> float:
    key = model_name.lower()
    in_price, out_price = MODEL_PRICING_PER_1K.get(key, (0.001, 0.002))
    return round((prompt_tokens / 1000.0) * in_price + (completion_tokens / 1000.0) * out_price, 6)


@dataclass
class LLMCompletionResult:
    content: str
    provider: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    latency_ms: int


async def _load_tenant_api_key(db: Optional[AsyncSession], tenant_id: Optional[str], provider: str) -> Optional[str]:
    if not db or not tenant_id:
        return None
    res = await db.execute(
        select(IntegrationConnection).where(
            IntegrationConnection.tenant_id == tenant_id,
            IntegrationConnection.provider == provider,
        )
    )
    conn = res.scalars().first()
    if not conn or not conn.encrypted_credentials:
        return None
    try:
        creds = json.loads(decrypt_secret(conn.encrypted_credentials))
        return creds.get("api_key")
    except Exception:
        return None


class LLMProviderRouter:
    """Provider-independent LLM abstraction with honest configuration reporting and usage logging."""

    @staticmethod
    async def get_provider_status(db: Optional[AsyncSession] = None, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        openai_key = await _load_tenant_api_key(db, tenant_id, "openai") or settings.OPENAI_API_KEY
        groq_key = await _load_tenant_api_key(db, tenant_id, "groq") or settings.GROQ_API_KEY
        anthropic_key = await _load_tenant_api_key(db, tenant_id, "anthropic") or settings.ANTHROPIC_API_KEY
        ollama_url = settings.OLLAMA_BASE_URL

        return {
            "default_provider": settings.DEFAULT_LLM_PROVIDER,
            "default_model": settings.DEFAULT_LLM_MODEL,
            "providers": {
                "groq": {
                    "configured": bool(groq_key),
                    "source": "tenant_or_env" if groq_key else "missing",
                    "default_model": settings.GROQ_DEFAULT_MODEL,
                },
                "openai": {"configured": bool(openai_key), "source": "tenant_or_env" if openai_key else "missing"},
                "anthropic": {"configured": bool(anthropic_key), "source": "tenant_or_env" if anthropic_key else "missing"},
                "ollama": {"configured": bool(ollama_url), "base_url": ollama_url},
            },
            "any_configured": bool(groq_key or openai_key or anthropic_key or ollama_url),
        }

    @staticmethod
    async def generate(
        db: AsyncSession,
        *,
        tenant_id: str,
        provider: Optional[str],
        model_name: Optional[str],
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        task_id: Optional[str] = None,
        agent_instance_id: Optional[str] = None,
        department_code: Optional[str] = None,
        json_mode: bool = False,
    ) -> LLMCompletionResult:
        chosen_provider = (provider or settings.DEFAULT_LLM_PROVIDER).lower()
        chosen_model = model_name or settings.DEFAULT_LLM_MODEL
        start = time.time()

        try:
            if chosen_provider == "groq":
                api_key = await _load_tenant_api_key(db, tenant_id, "groq") or settings.GROQ_API_KEY
                if not api_key:
                    raise ProviderNotConfiguredException("groq")
                groq_model = chosen_model if chosen_model not in ("gpt-4o", "gpt-4o-mini") else settings.GROQ_DEFAULT_MODEL
                result = await _call_openai(
                    api_key=api_key,
                    base_url=settings.GROQ_BASE_URL,
                    model_name=groq_model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    json_mode=json_mode,
                    provider_label="groq",
                )
            elif chosen_provider == "openai":
                api_key = await _load_tenant_api_key(db, tenant_id, "openai") or settings.OPENAI_API_KEY
                if not api_key:
                    raise ProviderNotConfiguredException("openai")
                result = await _call_openai(
                    api_key=api_key,
                    base_url=settings.OPENAI_BASE_URL,
                    model_name=chosen_model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    json_mode=json_mode,
                    provider_label="openai",
                )
            elif chosen_provider == "anthropic":
                api_key = await _load_tenant_api_key(db, tenant_id, "anthropic") or settings.ANTHROPIC_API_KEY
                if not api_key:
                    raise ProviderNotConfiguredException("anthropic")
                result = await _call_anthropic(
                    api_key=api_key,
                    model_name=chosen_model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            elif chosen_provider == "ollama":
                if not settings.OLLAMA_BASE_URL:
                    raise ProviderNotConfiguredException("ollama", "OLLAMA_BASE_URL is not configured.")
                result = await _call_ollama(
                    base_url=settings.OLLAMA_BASE_URL,
                    model_name=chosen_model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            else:
                raise ProviderNotConfiguredException(chosen_provider, f"Unsupported LLM provider '{chosen_provider}'.")

            latency = int((time.time() - start) * 1000)
            result.latency_ms = latency

            db.add(
                LLMUsageLog(
                    tenant_id=tenant_id,
                    task_id=task_id,
                    agent_instance_id=agent_instance_id,
                    department_code=department_code,
                    provider=result.provider,
                    model_name=result.model_name,
                    prompt_tokens=result.prompt_tokens,
                    completion_tokens=result.completion_tokens,
                    total_tokens=result.total_tokens,
                    estimated_cost_usd=result.estimated_cost_usd,
                    latency_ms=latency,
                    status="SUCCESS",
                )
            )
            await QuotaService.record_usage(
                db,
                tenant_id,
                tokens=result.total_tokens,
                cost_usd=result.estimated_cost_usd,
            )
            await db.flush()
            return result

        except ProviderNotConfiguredException as exc:
            latency = int((time.time() - start) * 1000)
            db.add(
                LLMUsageLog(
                    tenant_id=tenant_id,
                    task_id=task_id,
                    agent_instance_id=agent_instance_id,
                    department_code=department_code,
                    provider=chosen_provider,
                    model_name=chosen_model,
                    latency_ms=latency,
                    status="PROVIDER_UNCONFIGURED",
                    error_message=str(exc.detail.get("message", "")),
                )
            )
            await db.flush()
            raise
        except Exception as exc:
            latency = int((time.time() - start) * 1000)
            db.add(
                LLMUsageLog(
                    tenant_id=tenant_id,
                    task_id=task_id,
                    agent_instance_id=agent_instance_id,
                    department_code=department_code,
                    provider=chosen_provider,
                    model_name=chosen_model,
                    latency_ms=latency,
                    status="ERROR",
                    error_message=str(exc)[:500],
                )
            )
            await db.flush()
            raise


async def _call_openai(
    *,
    api_key: str,
    base_url: Optional[str],
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int,
    json_mode: bool,
    provider_label: str = "openai",
) -> LLMCompletionResult:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=api_key, base_url=base_url)
    kwargs: Dict[str, Any] = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    resp = await client.chat.completions.create(**kwargs)
    content = resp.choices[0].message.content or ""
    usage = resp.usage
    pt = int(usage.prompt_tokens) if usage else 0
    ct = int(usage.completion_tokens) if usage else 0
    return LLMCompletionResult(
        content=content,
        provider=provider_label,
        model_name=model_name,
        prompt_tokens=pt,
        completion_tokens=ct,
        total_tokens=pt + ct,
        estimated_cost_usd=estimate_cost_usd(model_name, pt, ct),
        latency_ms=0,
    )


async def _call_anthropic(
    *,
    api_key: str,
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int,
) -> LLMCompletionResult:
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=api_key)
    resp = await client.messages.create(
        model=model_name,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    content = "".join(block.text for block in resp.content if getattr(block, "type", None) == "text")
    pt = int(resp.usage.input_tokens) if resp.usage else 0
    ct = int(resp.usage.output_tokens) if resp.usage else 0
    return LLMCompletionResult(
        content=content,
        provider="anthropic",
        model_name=model_name,
        prompt_tokens=pt,
        completion_tokens=ct,
        total_tokens=pt + ct,
        estimated_cost_usd=estimate_cost_usd(model_name, pt, ct),
        latency_ms=0,
    )


async def _call_ollama(
    *,
    base_url: str,
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int,
) -> LLMCompletionResult:
    url = base_url.rstrip("/") + "/api/chat"
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            url,
            json={
                "model": model_name,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "options": {"temperature": temperature, "num_predict": max_tokens},
            },
        )
        resp.raise_for_status()
        data = resp.json()
    content = data.get("message", {}).get("content", "")
    pt = int(data.get("prompt_eval_count", 0))
    ct = int(data.get("eval_count", 0))
    return LLMCompletionResult(
        content=content,
        provider="ollama",
        model_name=model_name,
        prompt_tokens=pt,
        completion_tokens=ct,
        total_tokens=pt + ct,
        estimated_cost_usd=0.0,
        latency_ms=0,
    )
