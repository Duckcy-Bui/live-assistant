"""Provider Anthropic async cho L-11; đóng HTTP thật khi task bị huỷ."""
import asyncio
import json
from pathlib import Path
import time

import httpx

from .providers import ProviderError, StreamEvent, Usage, request_body


def read_shop_key():
    key = Path("~/.config/shopaikey/key").expanduser().read_text().strip()
    if not key or "\r" in key or "\n" in key:
        raise ProviderError("invalid_key")
    return key


class AsyncProvider:
    def __init__(self, *, client=None, key_reader=read_shop_key):
        self.client = client or httpx.AsyncClient(trust_env=False, follow_redirects=False,
                                                 timeout=httpx.Timeout(12), limits=httpx.Limits(max_connections=4))
        self.owns_client = client is None
        self.key_reader = key_reader

    async def aclose(self):
        if self.owns_client:
            await self.client.aclose()

    async def stream(self, model, prompt, *, system="", image=None, history=(), max_tokens=160):
        body = request_body("anthropic", model, prompt, system=system, image=image, max_tokens=max_tokens)
        if len(history) > 8 or any(m.get("role") not in {"user", "assistant"} or
                                  not isinstance(m.get("content"), str) for m in history):
            raise ProviderError("invalid_history")
        body["messages"] = [{"role": m["role"], "content": m["content"]} for m in history] + body["messages"]
        key = self.key_reader()
        headers = {"Authorization": "Bearer " + key, "anthropic-version": "2023-06-01",
                   "Accept": "text/event-stream"}
        start = time.monotonic()
        raw_usage = {}
        parts = []
        size = 0
        try:
            async with self.client.stream("POST", "https://api.shopaikey.com/v1/messages",
                                          json=body, headers=headers) as response:
                if response.status_code != 200:
                    raise ProviderError("http_" + str(response.status_code))
                if "text/event-stream" not in response.headers.get("content-type", ""):
                    raise ProviderError("not_sse")
                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        part = line[5:].removeprefix(" ")
                        size += len(part)
                        if size > 1_000_000:
                            raise ProviderError("sse_too_large")
                        parts.append(part)
                        continue
                    if line or not parts:
                        continue
                    data = json.loads("\n".join(parts)); parts, size = [], 0
                    kind = data.get("type")
                    if kind == "error" or "error" in data:
                        raise ProviderError("upstream_error")
                    if kind == "message_start":
                        raw_usage.update(data["message"].get("usage", {}))
                    elif kind == "message_delta":
                        raw_usage.update(data.get("usage", {}))
                    elif kind == "content_block_delta" and data["delta"].get("type") == "text_delta":
                        text = data["delta"]["text"]
                        if not isinstance(text, str):
                            raise ProviderError("invalid_text")
                        if text:
                            yield StreamEvent("text", text=text, elapsed_s=time.monotonic() - start)
                    elif kind == "message_stop":
                        yield StreamEvent("done", elapsed_s=time.monotonic() - start)
                        return
                    if kind in {"message_start", "message_delta"} and "input_tokens" in raw_usage:
                        usage = Usage(raw_usage["input_tokens"], raw_usage.get("output_tokens", 0),
                                      raw_usage.get("cache_read_input_tokens", 0),
                                      raw_usage.get("cache_creation_input_tokens", 0))
                        yield StreamEvent("usage", usage=usage, elapsed_s=time.monotonic() - start, usage_source=kind)
                raise ProviderError("truncated_stream")
        except asyncio.CancelledError:
            raise
        except httpx.HTTPError:
            raise ProviderError("network_error") from None
        except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
            raise ProviderError("invalid_sse") from None
