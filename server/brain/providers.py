"""Streaming SSE đồng bộ, không log prompt/ảnh/key, không retry ngầm."""
from __future__ import annotations

import base64
import json
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Iterable, Iterator
from .credentials import SHOP_KEY_PATH, brain_key_path
from .request_policy import options_for_model


class ProviderError(Exception):
    """Chỉ chứa thông báo cục bộ, không chứa body từ upstream."""


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def __post_init__(self):
        if any(type(v) is not int or v < 0 for v in vars(self).values()):
            raise ProviderError("Usage không hợp lệ")


@dataclass(frozen=True)
class StreamEvent:
    kind: str
    text: str = ""
    usage: Usage | None = None
    elapsed_s: float = 0
    usage_source: str | None = None
    stop_reason: str | None = None
    finish_reason: str | None = None


def termination_reason(value, protocol):
    """Metadata only: never log arbitrary upstream text as a reason."""
    if value is None:
        return None
    allowed = ({'end_turn', 'max_tokens', 'stop_sequence', 'tool_use', 'pause_turn',
                'refusal', 'model_context_window_exceeded'} if protocol == 'anthropic'
               else {'stop', 'length', 'tool_calls', 'content_filter', 'function_call'})
    return value if isinstance(value, str) and value in allowed else 'other'


def sse_data(lines: Iterable[bytes]) -> Iterator[str]:
    parts = []
    size = 0
    for raw in lines:
        line = raw.decode("utf-8").rstrip("\r\n")
        if not line:
            if parts:
                yield "\n".join(parts)
            parts, size = [], 0
        elif line.startswith("data:"):
            value = line[5:].removeprefix(" ")
            size += len(value)
            if size > 1_000_000:
                raise ProviderError("SSE event quá lớn")
            parts.append(value)
    if parts:
        # EOF không thay thế dấu kết thúc message của provider.
        yield "\n".join(parts)


def parse_stream(lines: Iterable[bytes], protocol: str, start: float | None = None):
    if protocol not in {"anthropic", "openai"}:
        raise ValueError("Protocol không hỗ trợ")
    start = time.monotonic() if start is None else start
    raw_usage = {}
    for data in sse_data(lines):
        if data == "[DONE]" and protocol == "openai":
            yield StreamEvent("done", elapsed_s=time.monotonic() - start)
            return
        try:
            event = json.loads(data)
            if not isinstance(event, dict):
                raise ValueError()
            if "error" in event or event.get("type") == "error":
                raise ProviderError("Upstream trả lỗi trong stream")
            text = ""
            usage = None
            if protocol == "anthropic":
                kind = event.get("type")
                if kind == "message_start":
                    raw_usage.update(event["message"].get("usage", {}))
                elif kind == "message_delta":
                    raw_usage.update(event.get("usage", {}))
                    delta = event.get('delta')
                    reason = termination_reason(delta.get('stop_reason') if isinstance(delta, dict) else None, 'anthropic')
                    if reason is not None:
                        yield StreamEvent('finish', stop_reason=reason, elapsed_s=time.monotonic() - start)
                elif kind == "content_block_delta" and event["delta"].get("type") == "text_delta":
                    text = event["delta"]["text"]
                elif kind == "message_stop":
                    yield StreamEvent("done", elapsed_s=time.monotonic() - start)
                    return
                if kind in {"message_start", "message_delta"} and "input_tokens" in raw_usage:
                    usage = Usage(raw_usage["input_tokens"], raw_usage.get("output_tokens", 0),
                                  raw_usage.get("cache_read_input_tokens", 0),
                                  raw_usage.get("cache_creation_input_tokens", 0))
            else:
                choices = event.get("choices", [])
                if choices:
                    text = choices[0].get("delta", {}).get("content") or ""
                    reason = termination_reason(choices[0].get('finish_reason'), 'openai')
                    if reason is not None:
                        yield StreamEvent('finish', finish_reason=reason, elapsed_s=time.monotonic() - start)
                u = event.get("usage")
                if u is not None:
                    cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
                    # OpenAI prompt_tokens bao gồm cached; Anthropic input_tokens không gồm cache.
                    usage = Usage(u["prompt_tokens"] - cached, u["completion_tokens"], cached)
            if text:
                if not isinstance(text, str):
                    raise ValueError()
                yield StreamEvent("text", text=text, elapsed_s=time.monotonic() - start)
            if usage is not None:
                yield StreamEvent("usage", usage=usage, elapsed_s=time.monotonic() - start,
                                  usage_source=kind if protocol == "anthropic" else "openai")
        except (ValueError, KeyError, TypeError, IndexError):
            raise ProviderError("SSE không đúng cấu trúc") from None
    raise ProviderError("Stream bị ngắt trước dấu kết thúc")


def request_body(protocol: str, model: str, prompt: str, *, system: str = "",
                 image: bytes | None = None, media_type: str = "image/jpeg", max_tokens: int = 160,
                 model_requests=None, system_cache_prefix: str | None = None):
    if protocol not in {"anthropic", "openai"} or not 1 <= max_tokens <= 8192:
        raise ValueError("Cấu hình request không hợp lệ")
    options = options_for_model(model, model_requests)
    if options and protocol != 'anthropic':
        raise ValueError('Tham số model này chỉ được hỗ trợ qua Anthropic Messages')
    if system_cache_prefix is not None:
        if (protocol != 'anthropic' or not isinstance(system_cache_prefix, str)
                or not system_cache_prefix.strip() or not isinstance(system, str)
                or not (system == system_cache_prefix or system.startswith(system_cache_prefix + '\n\n'))):
            raise ValueError('Prefix cache phải khớp nguyên văn system/profile ổn định')
    content = [{"type": "text", "text": prompt}]
    if image is not None:
        if media_type not in {"image/jpeg", "image/png", "image/webp"} or len(image) > 5_000_000:
            raise ValueError("Ảnh không hợp lệ")
        b64 = base64.b64encode(image).decode("ascii")
        block = ({"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}}
                 if protocol == "anthropic" else
                 {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{b64}"}})
        content.insert(0, block)
    body = {"model": model, "max_tokens": max_tokens, "stream": True,
            "messages": [{"role": "user", "content": content}]}
    if protocol == "anthropic":
        body.update(options)
        if system:
            if system_cache_prefix is None:
                body["system"] = system
            else:
                body["system"] = [{"type": "text", "text": system_cache_prefix,
                                   "cache_control": {"type": "ephemeral", "ttl": "5m"}}]
                suffix = system[len(system_cache_prefix):]
                if suffix:
                    body["system"].append({"type": "text", "text": suffix})
    else:
        body["stream_options"] = {"include_usage": True}
        if system:
            body["messages"].insert(0, {"role": "system", "content": system})
    return body


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError("Không chuyển tiếp request có key")


def stream(protocol: str, model: str, prompt: str, *, timeout_s: float = 45,
           key_path=SHOP_KEY_PATH, **kwargs):
    try:
        selected_key = brain_key_path(key_path)
    except ValueError:
        raise ProviderError('invalid_key_path') from None
    body = request_body(protocol, model, prompt, **kwargs)
    # Shop là endpoint duy nhất đã được duyệt gửi dữ liệu ở spike này.
    path = "/v1/messages" if protocol == "anthropic" else "/v1/chat/completions"
    try:
        key = selected_key.read_text().strip()
    except (OSError, UnicodeError):
        raise ProviderError('key_unavailable') from None
    if not key or "\n" in key or "\r" in key:
        raise ProviderError("Key không hợp lệ")
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
               "Accept": "text/event-stream", "anthropic-version": "2023-06-01"}
    req = urllib.request.Request("https://api.shopaikey.com" + path,
                                 data=json.dumps(body).encode(), headers=headers, method="POST")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    start = time.monotonic()
    try:
        with opener.open(req, timeout=timeout_s) as response:
            if "text/event-stream" not in response.headers.get("Content-Type", ""):
                raise ProviderError("Upstream không trả SSE")
            yield from parse_stream(response, protocol, start)
    except urllib.error.HTTPError as e:
        code = e.code
        unavailable = b"no available channel" in e.read(65536).lower()
        e.close()
        raise ProviderError(f"HTTP {code}" + (" model_unavailable" if unavailable else "")) from None
    except (urllib.error.URLError, socket.timeout, OSError, UnicodeError):
        raise ProviderError("Kết nối stream thất bại") from None
