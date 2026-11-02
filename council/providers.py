"""Provider adapters.

Most providers speak the OpenAI chat completions dialect, so one small httpx
client covers OpenAI, OpenRouter, Gemini, Hugging Face, xAI, DeepSeek, Groq,
Mistral, Together, Perplexity, Cerebras, Fireworks, SambaNova, local Ollama and
LM Studio, and any custom endpoint. Claude is reached through the local Claude
Code CLI, so it runs on whatever subscription is logged in there.
"""
from __future__ import annotations

import asyncio
import os
import re
import shlex
import shutil
import tempfile
import json
import time
from typing import AsyncIterator

import httpx

from .config import Seat, env, env_float, env_int


class ProviderError(RuntimeError):
    pass


# provider -> (base url, env var holding the key). An empty key name means the
# endpoint needs no key (local servers). Any base can be overridden with
# <PROVIDER>_BASE_URL, for example OLLAMA_BASE_URL=http://192.168.1.20:11434/v1
OPENAI_COMPAT: dict[str, tuple[str, str]] = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    "hf": ("https://router.huggingface.co/v1", "HF_TOKEN"),
    "xai": ("https://api.x.ai/v1", "XAI_API_KEY"),
    "deepseek": ("https://api.deepseek.com/v1", "DEEPSEEK_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    "together": ("https://api.together.xyz/v1", "TOGETHER_API_KEY"),
    "perplexity": ("https://api.perplexity.ai", "PERPLEXITY_API_KEY"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY"),
    "fireworks": ("https://api.fireworks.ai/inference/v1", "FIREWORKS_API_KEY"),
    "sambanova": ("https://api.sambanova.ai/v1", "SAMBANOVA_API_KEY"),
    "ollama": ("http://localhost:11434/v1", ""),
    "lmstudio": ("http://localhost:1234/v1", ""),
    # More direct APIs, each with its own key
    "moonshot": ("https://api.moonshot.ai/v1", "MOONSHOT_API_KEY"),
    "zai": ("https://api.z.ai/api/paas/v4", "ZAI_API_KEY"),
    "dashscope": ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "DASHSCOPE_API_KEY"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY"),
    # Another gateway that reaches many labs with one key (like OpenRouter)
    "aigateway": ("https://ai-gateway.vercel.sh/v1", "AI_GATEWAY_API_KEY"),
}

SPECIAL = ("claude_cli", "codex_cli", "gemini_cli", "cursor_cli", "anthropic", "mock", "custom")

# Subscription seats: the official CLI of each lab, logged in with the user's own
# plan. The council never touches their tokens; it only runs the CLI.
CLI_BINS = {
    "claude_cli": ("CLAUDE_BIN", ("claude",)),
    "codex_cli": ("CODEX_BIN", ("codex",)),
    "gemini_cli": ("GEMINI_BIN", ("gemini",)),
    "cursor_cli": ("CURSOR_BIN", ("cursor-agent", "agent")),
}
# API keys a CLI would prefer over the subscription login. Removed from the
# child process so billing never moves from the plan to an API account.
CLI_STRIP = {
    "claude_cli": ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"),
    "codex_cli": ("OPENAI_API_KEY", "CODEX_API_KEY"),
    "gemini_cli": ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI"),
    "cursor_cli": ("CURSOR_API_KEY",),
}
CLI_LABEL = {"claude_cli": "Claude Code CLI", "codex_cli": "Codex CLI (ChatGPT)", "gemini_cli": "Gemini CLI",
             "cursor_cli": "Cursor CLI"}


def cli_bin(provider: str) -> str | None:
    """Path of the CLI for a subscription seat, or None when it is not installed."""
    var, names = CLI_BINS[provider]
    custom = env(var)
    for name in ((custom,) if custom else names):
        found = shutil.which(name)
        if found:
            return found
    return None


def cli_env(provider: str) -> dict:
    strip = set(CLI_STRIP.get(provider, ()))
    child = {k: v for k, v in os.environ.items() if k not in strip}
    child["COUNCIL_NESTED"] = "1"
    return child


def known_providers() -> list[str]:
    return sorted(set(OPENAI_COMPAT) | set(SPECIAL))


# ------------------------------------------------------------------ secrets

_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.=]{8,}"),
)


def redact(text: str) -> str:
    """Remove anything that looks like a key before it reaches a transcript."""
    if not text:
        return text
    for name, value in os.environ.items():
        if value and len(value) > 8 and (name.endswith("_API_KEY") or name.endswith("_TOKEN")):
            text = text.replace(value, "[redacted]")
    for pat in _SECRET_PATTERNS:
        text = pat.sub("[redacted]", text)
    return text


# ------------------------------------------------------------------ credentials

def compat_info(provider: str) -> tuple[str, str] | None:
    if provider == "custom":
        return env("CUSTOM_BASE_URL"), "CUSTOM_API_KEY"
    info = OPENAI_COMPAT.get(provider)
    if info is None:
        return None
    override = env(f"{provider.upper()}_BASE_URL")
    return (override or info[0]), info[1]


def credential_problem(provider: str) -> str | None:
    """None when the provider is usable, otherwise a short human reason."""
    if provider == "mock":
        return None
    if provider in CLI_BINS:
        if cli_bin(provider):
            return None
        return f"{CLI_LABEL[provider]} not installed (see Connections)"
    if provider == "anthropic":
        return None if env("ANTHROPIC_API_KEY") else "ANTHROPIC_API_KEY missing"
    info = compat_info(provider)
    if info is None:
        return f"unknown provider {provider}"
    base, key_name = info
    if not base:
        return "CUSTOM_BASE_URL missing"
    if provider == "custom":
        return None  # a custom local endpoint may not need a key
    if key_name and not env(key_name):
        return f"{key_name} missing"
    return None


# ------------------------------------------------------------------ http

def _flatten(content) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return str(content)


def _clean(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


async def _post_json(url: str, headers: dict, payload: dict, timeout: float) -> dict:
    last: Exception | None = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                r = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            last = e
            if attempt < 2:
                await asyncio.sleep(2 * (attempt + 1))
                continue
            raise ProviderError(redact(f"network error: {e!r}")) from e
        if r.status_code in (429, 500, 502, 503, 504) and attempt < 2:
            await asyncio.sleep(2 * (attempt + 1))
            continue
        if r.status_code >= 400:
            raise ProviderError(redact(f"HTTP {r.status_code}: {r.text[:300]}"))
        return r.json()
    raise ProviderError(redact(f"request failed: {last!r}"))


def _citations(data: dict) -> list[str]:
    """Perplexity returns the pages its built in search used."""
    urls = data.get("citations") or []
    if not urls:
        urls = [r.get("url") for r in data.get("search_results") or [] if isinstance(r, dict)]
    return [u for u in urls if isinstance(u, str) and u][:10]


async def _openai_compat(provider, model, system, prompt, max_tokens, temperature, timeout) -> str:
    info = compat_info(provider)
    if info is None:
        raise ProviderError(f"unknown provider {provider}")
    base, key_name = info
    key = env(key_name) if key_name else ""
    if not base:
        raise ProviderError("base url missing")
    if key_name and not key and provider != "custom":
        raise ProviderError(f"{key_name} missing")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    payload: dict = {"model": model, "messages": messages}
    if provider == "openai":
        # Newer OpenAI models reject max_tokens and non default temperature.
        payload["max_completion_tokens"] = max_tokens
    else:
        payload["max_tokens"] = max_tokens
        payload["temperature"] = temperature
    headers = {"Authorization": f"Bearer {key or 'none'}"}
    if provider == "openrouter":
        headers["X-Title"] = "Super Council"
        headers["HTTP-Referer"] = "https://github.com/yontanbe/super-council"
        order = [x.strip() for x in env("OPENROUTER_PROVIDER_ORDER").split(",") if x.strip()]
        if order:
            payload["provider"] = {"order": order}
    data = await _post_json(base.rstrip("/") + "/chat/completions", headers, payload, timeout)
    try:
        content = data["choices"][0]["message"].get("content")
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ProviderError(f"unexpected response: {str(data)[:300]}")
    text = _clean(_flatten(content))
    if provider == "perplexity":
        cites = _citations(data)
        if cites:
            text += "\n\nSources (perplexity built in search): " + ", ".join(cites)
    return text


async def _anthropic(model, system, prompt, max_tokens, timeout) -> str:
    key = env("ANTHROPIC_API_KEY")
    if not key:
        raise ProviderError("ANTHROPIC_API_KEY missing")
    payload: dict = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        payload["system"] = system
    data = await _post_json(
        "https://api.anthropic.com/v1/messages",
        {"x-api-key": key, "anthropic-version": "2023-06-01"},
        payload,
        timeout,
    )
    blocks = data.get("content") or []
    return _clean("".join(b.get("text", "") for b in blocks if b.get("type") == "text"))


# ------------------------------------------------------------------ claude cli

_claude_sems: dict[int, asyncio.Semaphore] = {}


def _claude_sem() -> asyncio.Semaphore:
    loop_id = id(asyncio.get_running_loop())
    if loop_id not in _claude_sems:
        _claude_sems[loop_id] = asyncio.Semaphore(max(1, env_int("COUNCIL_CLAUDE_CONCURRENCY", 2)))
    return _claude_sems[loop_id]


async def _claude_cli(model: str, system: str, prompt: str, timeout: float) -> str:
    """Run a headless Claude Code call. Uses the logged in subscription.

    Safety choices: the child runs in an empty temp dir (so it cannot load this
    project's MCP config), carries COUNCIL_NESTED=1 (council tools refuse to run
    in it) and never sees ANTHROPIC_API_KEY (which would silently switch billing
    from the subscription to the API).
    """
    exe = shutil.which(env("CLAUDE_BIN", "claude"))
    if not exe:
        raise ProviderError("claude CLI not found. Install Claude Code and run claude login")
    cmd = [exe, "-p", "--model", model, "--output-format", "text"]
    cmd += shlex.split(env("CLAUDE_CLI_EXTRA_ARGS"))
    child_env = {
        k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
    }
    child_env["COUNCIL_NESTED"] = "1"
    full = f"{system}\n\n{prompt}" if system else prompt
    async with _claude_sem():
        with tempfile.TemporaryDirectory() as tmp:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=tmp,
                env=child_env,
            )
            try:
                out, err = await asyncio.wait_for(proc.communicate(full.encode()), timeout)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                raise ProviderError("claude CLI timed out")
    if proc.returncode != 0:
        raise ProviderError(redact(f"claude CLI exit {proc.returncode}: {err.decode()[:300]}"))
    return out.decode().strip()


# ------------------------------------------------------------------ mock

async def _mock(seat: Seat, system: str, prompt: str) -> str:
    """Offline provider for tests. mock:fail always errors.

    It reacts to a few markers so every engine path can be tested offline."""
    if seat.model == "fail":
        await asyncio.sleep(env_float("COUNCIL_MOCK_DELAY", 0.01) / 2)
        raise ProviderError("mock failure")
    delay = env_float("COUNCIL_MOCK_DELAY", 0.01)
    await asyncio.sleep(delay * (0.5 + (sum(map(ord, seat.model + prompt[:40])) % 100) / 100))
    if "JSON array" in prompt:
        return (
            '["first sub question about the topic", "second sub question about risks", '
            '"second sub question about the risks", "third sub question about evidence"]'
        )
    if "Reply with the single word OK" in prompt:
        return "OK"
    if "QUESTION TO " in prompt and "CROSS EXAMINATION REPLY" not in prompt:
        m = re.search(r"QUESTION TO ([^:\n]+):", prompt)
        target = m.group(1).strip() if m else "someone"
        return f"QUESTION TO {target}: what evidence supports your main claim?"
    if "CROSS EXAMINATION REPLY" in prompt:
        return f"[{seat.label}] mock reply: the evidence is thin, I concede part of the point."
    head = prompt.strip().splitlines()[0][:80] if prompt.strip() else ""
    text = f"[{seat.label}] mock answer. Prompt started with: {head}"
    if env("COUNCIL_MOCK_RICH") == "1":
        text = _mock_rich(seat, system, prompt)
    if "GAPS:" in system and "GAPS:" not in text:
        text += f"\nGAPS: independent data on {seat.model} market share; customer churn figures"
    if "CONFIDENCE:" in system and "CONFIDENCE:" not in text:
        text += f"\nCONFIDENCE: {5 + sum(map(ord, seat.model)) % 5}/10"
    return text


def _mock_rich(seat: Seat, system: str, prompt: str) -> str:
    """Longer, realistic looking mock text for UI demos (COUNCIL_MOCK_RICH=1)."""
    n = sum(map(ord, seat.model)) % 7
    growth, margin = 12 + n * 3, 18 + n
    if "chair of a multi-model research council" in system:
        return (
            "Where the council agrees\nDemand looks real but concentrated in a few large customers [S1]. "
            f"Every seat accepts revenue growth near {growth}% as the base case.\n\n"
            "Where it disagrees and why\nmock/bear and mock/gamma think margins peak this cycle; "
            "mock/alpha expects operating leverage to carry them higher.\n\n"
            "Dissent register\n- Margin durability: alpha versus bear. A two year gross margin series would settle it.\n\n"
            f"Claim check\n- {growth}% growth: verified [S1]\n- {margin * 2}% share gain: UNVERIFIED\n\n"
            "Confidence (low, medium or high) and why\nMedium. The evidence covers the last year only."
        )
    if "Reviewer" in system:
        return "The report leans on one source [S1]. The share figure has no citation. Missing counter evidence on pricing."
    return (
        f"From my seat the core question turns on growth and durability. The evidence shows revenue growth "
        f"of about {growth}% [S1] and an operating margin near {margin}% [S2].\n\n"
        f"- Strongest point for: customers keep expanding usage.\n- Strongest point against: a {margin * 2}% "
        "share figure that I could not verify (unverified).\n- What would change my mind: two quarters of "
        "slowing net retention.\n\nGAPS: no segment data."
        + (f"\nCONFIDENCE: {5 + n % 5}/10" if "CONFIDENCE:" in system else "")
    )


# ------------------------------------------------------------------ entry points

async def _resolve(seat: Seat) -> Seat:
    """openrouter:@kimi and friends -> the newest real model id."""
    if not seat.model.startswith("@"):
        return seat
    from . import live_models

    await live_models.ensure()
    real = live_models.resolve_seat(seat)
    if real.model.startswith("@"):
        raise ProviderError(f"unknown model alias {seat.model} (aliases work with openrouter: @openai, @claude, "
                            f"@gemini, @kimi, @glm, @deepseek, @qwen, @grok, @nemotron, add -fast for the small one)")
    return real


async def complete(
    seat: Seat, system: str, prompt: str, *, max_tokens: int | None = None, timeout: float | None = None
) -> str:
    max_tokens = max_tokens or env_int("COUNCIL_MAX_TOKENS", 4000)
    temperature = env_float("COUNCIL_TEMPERATURE", 0.6)
    timeout = timeout or env_int("COUNCIL_TIMEOUT", 240)
    seat = await _resolve(seat)
    p = seat.provider
    if p == "mock":
        return await _mock(seat, system, prompt)
    if p == "claude_cli":
        return await _claude_cli(seat.model, system, prompt, timeout)
    if p in _PARSERS:
        parts = [c async for c in stream(seat, "", [{"role": "user", "content": f"{system}\n\n{prompt}" if system else prompt}],
                                         timeout=timeout)]
        return "".join(parts).strip()
    if p == "anthropic":
        return await _anthropic(seat.model, system, prompt, max_tokens, timeout)
    return await _openai_compat(p, seat.model, system, prompt, max_tokens, temperature, timeout)


async def ping(seat: Seat, timeout: float = 60) -> tuple[bool, float, str]:
    """A tiny real call. Returns (ok, seconds, note). 64 tokens, not 5, because
    reasoning models spend tokens before they answer."""
    t0 = time.monotonic()
    try:
        text = await complete(seat, "", "Reply with the single word OK.", max_tokens=64, timeout=timeout)
        dt = time.monotonic() - t0
        if not text.strip():
            return False, dt, "empty reply (reasoning model? raise COUNCIL_MAX_TOKENS)"
        return True, dt, text.strip().replace("\n", " ")[:60]
    except Exception as e:
        return False, time.monotonic() - t0, redact(str(e))[:200]


# ------------------------------------------------------------------ streaming chat

class _ThinkFilter:
    """Removes <think>...</think> blocks from a stream, even when a tag is
    split across chunks."""

    OPEN, CLOSE = "<think>", "</think>"

    def __init__(self) -> None:
        self.buf = ""
        self.inside = False

    @staticmethod
    def _partial_tail(text: str, tag: str) -> int:
        for k in range(min(len(tag) - 1, len(text)), 0, -1):
            if tag.startswith(text[-k:]):
                return k
        return 0

    def feed(self, chunk: str) -> str:
        self.buf += chunk
        out = []
        while self.buf:
            if self.inside:
                i = self.buf.find(self.CLOSE)
                if i < 0:
                    keep = self._partial_tail(self.buf, self.CLOSE)
                    self.buf = self.buf[len(self.buf) - keep:] if keep else ""
                    break
                self.buf = self.buf[i + len(self.CLOSE):]
                self.inside = False
            else:
                i = self.buf.find(self.OPEN)
                if i < 0:
                    keep = self._partial_tail(self.buf, self.OPEN)
                    out.append(self.buf[: len(self.buf) - keep])
                    self.buf = self.buf[len(self.buf) - keep:]
                    break
                out.append(self.buf[:i])
                self.buf = self.buf[i + len(self.OPEN):]
                self.inside = True
        return "".join(out)

    def flush(self) -> str:
        rest = "" if self.inside else self.buf
        self.buf = ""
        return rest


def _flat_prompt(system: str, messages: list[dict]) -> str:
    """One prompt for back ends that take a single text (claude CLI, mock)."""
    parts = [system] if system else []
    if len(messages) > 1:
        parts.append("CONVERSATION SO FAR:")
        for m in messages[:-1]:
            who = "User" if m.get("role") == "user" else "Assistant"
            parts.append(f"{who}: {m.get('content', '')}")
        parts.append("Now answer the user's latest message.")
    if messages:
        parts.append(f"User: {messages[-1].get('content', '')}")
    return "\n\n".join(parts)


async def _sse_lines(url: str, headers: dict, payload: dict, timeout: float) -> AsyncIterator[str]:
    async with httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=30)) as client:
        try:
            async with client.stream("POST", url, headers=headers, json=payload) as r:
                if r.status_code >= 400:
                    body = (await r.aread()).decode(errors="replace")
                    raise ProviderError(redact(f"HTTP {r.status_code}: {body[:300]}"))
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        yield line[5:].strip()
        except httpx.HTTPError as e:
            raise ProviderError(redact(f"network error: {e!r}")) from e


async def _stream_openai_compat(seat: Seat, system: str, messages: list[dict], max_tokens: int,
                                temperature: float, timeout: float) -> AsyncIterator[str]:
    info = compat_info(seat.provider)
    if info is None:
        raise ProviderError(f"unknown provider {seat.provider}")
    base, key_name = info
    key = env(key_name) if key_name else ""
    if key_name and not key and seat.provider != "custom":
        raise ProviderError(f"{key_name} missing")
    msgs = ([{"role": "system", "content": system}] if system else []) + list(messages)
    payload: dict = {"model": seat.model, "messages": msgs, "stream": True}
    if seat.provider == "openai":
        payload["max_completion_tokens"] = max_tokens
    else:
        payload["max_tokens"] = max_tokens
        payload["temperature"] = temperature
    headers = {"Authorization": f"Bearer {key or 'none'}"}
    if seat.provider == "openrouter":
        headers["X-Title"] = "Super Council"
        headers["HTTP-Referer"] = "https://github.com/yontanbe/super-council"
        order = [x.strip() for x in env("OPENROUTER_PROVIDER_ORDER").split(",") if x.strip()]
        if order:
            payload["provider"] = {"order": order}
    cites: list[str] = []
    async for data in _sse_lines(base.rstrip("/") + "/chat/completions", headers, payload, timeout):
        if data == "[DONE]":
            break
        try:
            obj = json.loads(data)
        except json.JSONDecodeError:
            continue
        if isinstance(obj.get("error"), dict):
            raise ProviderError(redact(str(obj["error"].get("message") or obj["error"])[:300]))
        cites = _citations(obj) or cites
        for ch in obj.get("choices") or []:
            piece = _flatten((ch.get("delta") or {}).get("content"))
            if piece:
                yield piece
    if seat.provider == "perplexity" and cites:
        yield "\n\nSources: " + ", ".join(cites)


async def _stream_anthropic(seat: Seat, system: str, messages: list[dict], max_tokens: int,
                            timeout: float) -> AsyncIterator[str]:
    key = env("ANTHROPIC_API_KEY")
    if not key:
        raise ProviderError("ANTHROPIC_API_KEY missing")
    payload: dict = {"model": seat.model, "max_tokens": max_tokens, "messages": list(messages), "stream": True}
    if system:
        payload["system"] = system
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    async for data in _sse_lines("https://api.anthropic.com/v1/messages", headers, payload, timeout):
        try:
            obj = json.loads(data)
        except json.JSONDecodeError:
            continue
        if obj.get("type") == "content_block_delta" and (obj.get("delta") or {}).get("type") == "text_delta":
            yield obj["delta"].get("text", "")
        elif obj.get("type") == "error":
            raise ProviderError(redact(str(obj.get("error"))[:300]))


def _cli_text(obj: dict) -> tuple[str, str]:
    """(partial text, final text) from one claude CLI stream-json line."""
    if obj.get("type") == "stream_event":
        ev = obj.get("event") or {}
        d = ev.get("delta") or {}
        if ev.get("type") == "content_block_delta" and d.get("type") == "text_delta":
            return d.get("text", ""), ""
    if obj.get("type") == "result" and isinstance(obj.get("result"), str):
        return "", obj["result"]
    return "", ""


async def _stream_claude_cli(seat: Seat, system: str, messages: list[dict], timeout: float) -> AsyncIterator[str]:
    """Stream from the logged in Claude Code CLI (subscription billing). Same
    safety as _claude_cli: no API key, empty temp dir, COUNCIL_NESTED=1."""
    exe = shutil.which(env("CLAUDE_BIN", "claude"))
    if not exe:
        raise ProviderError("claude CLI not found. Install Claude Code and run claude login")
    cmd = [exe, "-p", "--model", seat.model, "--output-format", "stream-json", "--include-partial-messages",
           "--verbose"] + shlex.split(env("CLAUDE_CLI_EXTRA_ARGS"))
    child_env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    child_env["COUNCIL_NESTED"] = "1"
    prompt = _flat_prompt(system, messages)
    got_partial = False
    final = ""
    async with _claude_sem():
        with tempfile.TemporaryDirectory() as tmp:
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE, cwd=tmp, env=child_env, limit=2**22)
            proc.stdin.write(prompt.encode())
            await proc.stdin.drain()
            proc.stdin.close()
            deadline = time.monotonic() + timeout
            try:
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise ProviderError("claude CLI timed out")
                    line = await asyncio.wait_for(proc.stdout.readline(), left)
                    if not line:
                        break
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    part, fin = _cli_text(obj)
                    if part:
                        got_partial = True
                        yield part
                    if fin:
                        final = fin
                await proc.wait()
            except (asyncio.TimeoutError, asyncio.CancelledError, GeneratorExit):
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()
                raise
            if proc.returncode not in (0, None) and not (got_partial or final):
                err = (await proc.stderr.read()).decode(errors="replace")
                raise ProviderError(redact(f"claude CLI exit {proc.returncode}: {err[:300]}"))
    if not got_partial and final:
        yield final


_cli_sems: dict[tuple[str, int], asyncio.Semaphore] = {}


def _cli_sem(provider: str) -> asyncio.Semaphore:
    key = (provider, id(asyncio.get_running_loop()))
    if key not in _cli_sems:
        _cli_sems[key] = asyncio.Semaphore(max(1, env_int("COUNCIL_CLI_CONCURRENCY", 2)))
    return _cli_sems[key]


class _CliState:
    def __init__(self) -> None:
        self.texts: dict[str, str] = {}
        self.final = ""
        self.error = ""
        self.emitted = False


def _parse_codex(obj: dict, st: _CliState) -> str:
    """codex exec --json: item.* events carry agent_message text; turn.failed
    and error carry failures."""
    t = obj.get("type", "")
    if t in ("item.completed", "item.updated", "item.started"):
        item = obj.get("item") or {}
        if item.get("type") not in ("agent_message", "assistant_message"):
            return ""
        iid, text = str(item.get("id", "")), item.get("text") or ""
        prev = st.texts.get(iid, "")
        if not text.startswith(prev):
            return ""
        st.texts[iid] = text
        delta = text[len(prev):]
        if delta and not prev and st.emitted:
            delta = "\n\n" + delta
        return delta
    if t == "turn.failed":
        st.error = str((obj.get("error") or {}).get("message") or "turn failed")
    elif t == "error":
        st.error = str(obj.get("message") or "error")
    return ""


def _parse_gemini(obj: dict, st: _CliState) -> str:
    """gemini -o stream-json: message events (role assistant, delta true),
    result (status success or error) and error events."""
    t = obj.get("type", "")
    if t == "message" and obj.get("role") == "assistant":
        return str(obj.get("content") or "")
    if t == "result" and obj.get("status") == "error":
        st.error = str((obj.get("error") or {}).get("message") or "error")
    elif t == "error" and obj.get("severity", "error") == "error":
        st.error = str(obj.get("message") or "error")
    return ""


def _parse_cursor(obj: dict, st: _CliState) -> str:
    """agent -p --output-format stream-json --stream-partial-output: only
    assistant events with timestamp_ms and without model_call_id are new text;
    the terminal result event carries the full answer."""
    t = obj.get("type", "")
    if t == "assistant" and "timestamp_ms" in obj and "model_call_id" not in obj:
        content = (obj.get("message") or {}).get("content") or []
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    if t == "result":
        if obj.get("is_error") or obj.get("subtype") not in (None, "success"):
            st.error = str(obj.get("result") or obj.get("error") or "error")
        else:
            st.final = str(obj.get("result") or "")
    return ""


def _cli_command(provider: str, exe: str, model: str, prompt: str, tmp: str) -> tuple[list[str], bool]:
    """(argv, send prompt on stdin)."""
    use_model = model and model.lower() not in ("default", "auto", "")
    if provider == "codex_cli":
        cmd = [exe, "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only",
               "--color", "never", "--cd", tmp]
        if use_model:
            cmd += ["-m", model]
        return cmd + shlex.split(env("CODEX_CLI_EXTRA_ARGS")) + ["-"], True
    if provider == "gemini_cli":
        cmd = [exe, "-o", "stream-json", "--skip-trust"]
        if use_model:
            cmd += ["-m", model]
        return cmd + shlex.split(env("GEMINI_CLI_EXTRA_ARGS")) + ["-p", "Answer the request above."], True
    if provider == "cursor_cli":
        cmd = [exe, "-p", "--output-format", "stream-json", "--stream-partial-output", "--mode", "ask",
               "--trust", "--workspace", tmp]
        if use_model:
            cmd += ["--model", model]
        limit = env_int("CURSOR_CLI_MAX_PROMPT", 120000)
        if len(prompt) > limit:
            prompt = prompt[: limit // 2] + "\n\n[middle of the prompt cut for length]\n\n" + prompt[-limit // 2:]
        return cmd + shlex.split(env("CURSOR_CLI_EXTRA_ARGS")) + [prompt], False
    raise ProviderError(f"not a CLI provider: {provider}")


_PARSERS = {"codex_cli": _parse_codex, "gemini_cli": _parse_gemini, "cursor_cli": _parse_cursor}


async def _stream_cli(seat: Seat, system: str, messages: list[dict], timeout: float) -> AsyncIterator[str]:
    """Run a subscription CLI headless in an empty temp dir and stream its
    answer. Same safety as claude_cli: the plan's own login, API keys
    stripped, COUNCIL_NESTED=1, read only or ask mode, no project config."""
    exe = cli_bin(seat.provider)
    if not exe:
        raise ProviderError(f"{CLI_LABEL[seat.provider]} not installed (see Connections)")
    prompt = _flat_prompt(system, messages)
    parse, st = _PARSERS[seat.provider], _CliState()
    async with _cli_sem(seat.provider):
        with tempfile.TemporaryDirectory() as tmp:
            cmd, via_stdin = _cli_command(seat.provider, exe, seat.model, prompt, tmp)
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE, cwd=tmp, env=cli_env(seat.provider), limit=2**22)
            if via_stdin:
                proc.stdin.write(prompt.encode())
                await proc.stdin.drain()
            proc.stdin.close()
            deadline = time.monotonic() + timeout
            try:
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise asyncio.TimeoutError
                    line = await asyncio.wait_for(proc.stdout.readline(), left)
                    if not line:
                        break
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    delta = parse(obj, st)
                    if delta:
                        st.emitted = True
                        yield delta
                await proc.wait()
            except asyncio.TimeoutError:
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()
                last = f" (last message: {st.error})" if st.error else ""
                raise ProviderError(redact(f"{CLI_LABEL[seat.provider]} timed out after {int(timeout)}s{last}"))
            except (asyncio.CancelledError, GeneratorExit):
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()
                raise
            err = ""
            if proc.returncode not in (0, None) or (st.error and not st.emitted):
                err = (await proc.stderr.read()).decode(errors="replace").strip()
    if not st.emitted and st.final:
        yield st.final
        st.emitted = True
    if not st.emitted:
        why = st.error or err[-400:] or f"exit code {proc.returncode}"
        raise ProviderError(redact(f"{CLI_LABEL[seat.provider]}: {why}"))


def _mock_chat(seat: Seat, messages: list[dict]) -> str:
    last = (messages[-1].get("content", "") if messages else "").strip()
    first = last.splitlines()[0][:120] if last else ""
    if env("COUNCIL_MOCK_RICH") == "1":
        return (
            f"Here is how I would think about **{first}**.\n\n"
            "1. **Start with the evidence.** The strongest studies point in one direction, but the effect is "
            "smaller than headlines suggest [S1].\n"
            "2. **Look at the tradeoffs.** What works on average may not fit your situation.\n"
            "3. **Decide what would change your mind.** A large, independent replication would.\n\n"
            f"| Factor | Weight |\n|---|---|\n| Evidence quality | high |\n| Personal fit | medium |\n\n"
            f"In short: a reasonable answer exists, but check the numbers before you act. ({seat.label})"
        )
    return f"[{seat.label}] mock reply to: {first}"


async def stream(seat: Seat, system: str, messages: list[dict], *, max_tokens: int | None = None,
                 timeout: float | None = None) -> AsyncIterator[str]:
    """Stream one model's reply to a chat. messages is a list of {role, content}
    with role user or assistant; the last one is the user's new message."""
    max_tokens = max_tokens or env_int("COUNCIL_MAX_TOKENS", 4000)
    temperature = env_float("COUNCIL_TEMPERATURE", 0.6)
    timeout = timeout or env_int("COUNCIL_TIMEOUT", 240)
    seat = await _resolve(seat)
    p = seat.provider
    if p == "mock":
        if seat.model == "fail":
            raise ProviderError("mock failure")
        delay = env_float("COUNCIL_MOCK_DELAY", 0.01) / 25
        for word in re.findall(r"\S+\s*|\s+", _mock_chat(seat, messages)):
            await asyncio.sleep(delay)
            yield word
        return
    if p == "claude_cli":
        gen = _stream_claude_cli(seat, system, messages, timeout)
    elif p in _PARSERS:
        gen = _stream_cli(seat, system, messages, timeout)
    elif p == "anthropic":
        gen = _stream_anthropic(seat, system, messages, max_tokens, timeout)
    else:
        gen = _stream_openai_compat(seat, system, messages, max_tokens, temperature, timeout)
    filt = _ThinkFilter()
    async for chunk in gen:
        out = filt.feed(chunk)
        if out:
            yield out
    tail = filt.flush()
    if tail:
        yield tail


async def _cursor_models() -> list[str]:
    """Models the logged in Cursor account can use (agent models)."""
    exe = cli_bin("cursor_cli")
    if not exe:
        raise ProviderError("Cursor CLI not installed")
    try:
        proc = await asyncio.create_subprocess_exec(exe, "models", stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.PIPE, env=cli_env("cursor_cli"))
        out, _ = await asyncio.wait_for(proc.communicate(), 30)
    except (OSError, asyncio.TimeoutError):
        return ["auto"]
    ids = []
    for line in out.decode(errors="replace").splitlines():
        m = re.match(r"^\s*(?:[-*•]\s*)?([a-z0-9][\w.\-]*[a-z0-9])(?:\s|$)", line.strip().lower())
        if m and m.group(1) not in ("available", "models", "model") and m.group(1) not in ids:
            ids.append(m.group(1))
    return ids or ["auto"]


async def list_models(provider: str) -> list[str]:
    """Ask a provider which model ids the current key can use. For openrouter
    the public live list is used: text models only, newest first."""
    provider = provider.lower()
    if provider == "openrouter":
        from . import live_models

        rows = await live_models.ensure()
        if rows:
            return [r["id"] for r in sorted(live_models.text_models(rows), key=lambda r: (-r["created"], r["id"]))]
    if provider == "claude_cli":
        return ["opus", "sonnet", "haiku"]
    if provider == "codex_cli":
        return ["default"] + [m.strip() for m in env("CODEX_MODELS").split(",") if m.strip()]
    if provider == "gemini_cli":
        return ["default"] + [m.strip() for m in env("GEMINI_CLI_MODELS", "gemini-2.5-pro,gemini-2.5-flash").split(",") if m.strip()]
    if provider == "cursor_cli":
        return await _cursor_models()
    if provider == "mock":
        return ["echo", "fail"]
    problem = credential_problem(provider)
    if problem:
        raise ProviderError(problem)
    async with httpx.AsyncClient(timeout=30) as client:
        if provider == "anthropic":
            r = await client.get(
                "https://api.anthropic.com/v1/models?limit=100",
                headers={"x-api-key": env("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
            )
        else:
            base, key_name = compat_info(provider)  # type: ignore[misc]
            key = env(key_name) if key_name else ""
            r = await client.get(
                base.rstrip("/") + "/models", headers={"Authorization": f"Bearer {key or 'none'}"}
            )
    if r.status_code >= 400:
        raise ProviderError(redact(f"HTTP {r.status_code}: {r.text[:300]}"))
    rows = r.json().get("data") or r.json().get("models") or []
    return sorted(str(x.get("id") or x.get("name")) for x in rows if isinstance(x, dict))
