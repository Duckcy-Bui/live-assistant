"""Provider Anthropic async cho L-11; đóng HTTP thật khi task bị huỷ."""
import asyncio
import json
import time

import httpx

from .providers import ProviderError, StreamEvent, Usage, request_body, termination_reason
from .credentials import SHOP_KEY_PATH, brain_key_path, validate_model_key_paths, model_key_path
from .request_policy import validate_model_requests
from .transport_trace import TransportTrace


def read_shop_key(key_path=SHOP_KEY_PATH):
    try:
        path = brain_key_path(key_path)
    except ValueError:
        raise ProviderError('invalid_key_path') from None
    try:
        key = path.read_text().strip()
    except (OSError, UnicodeError):
        raise ProviderError('key_unavailable') from None
    if not key or "\r" in key or "\n" in key:
        raise ProviderError("invalid_key")
    return key


class AsyncProvider:
    def __init__(self, *, client=None, key_reader=None, timeout_factory=asyncio.timeout,
                 monotonic=time.monotonic, key_path=SHOP_KEY_PATH, model_requests=None, model_key_paths=None, system_cache_prefixes=()):
        if (not isinstance(system_cache_prefixes, (list, tuple)) or len(system_cache_prefixes) > 4
                or any(not isinstance(p, str) or not p.strip() for p in system_cache_prefixes)):
            raise ValueError('Prefix cache không hợp lệ')
        self.system_cache_prefixes = tuple(system_cache_prefixes)
        self.key_path = brain_key_path(key_path)
        self.model_key_paths = validate_model_key_paths({} if model_key_paths is None else model_key_paths)
        self.model_requests = validate_model_requests({} if model_requests is None else model_requests)
        self.client = client or httpx.AsyncClient(trust_env=False, follow_redirects=False,
                                                 timeout=httpx.Timeout(12), limits=httpx.Limits(max_connections=6))
        self.owns_client = client is None
        self.key_reader = key_reader
        self.timeout_factory = timeout_factory
        self.monotonic = monotonic

    async def aclose(self):
        if self.owns_client:
            await self.client.aclose()

    supports_header_collection = True
    supports_transport_trace = True

    async def stream(self, model, prompt, *, system="", image=None, history=(), max_tokens=160,
                     header_timeout_s=8, read_idle_timeout_s=30, header_collect_timeout_s=None, transport_trace=None):
        prefix = max((p for p in self.system_cache_prefixes
                      if system == p or system.startswith(p + '\n\n')), key=len, default=None)
        body = request_body("anthropic", model, prompt, system=system, image=image, max_tokens=max_tokens,
                            model_requests=self.model_requests, system_cache_prefix=prefix)
        if len(history) > 8 or any(m.get("role") not in {"user", "assistant"} or
                                  not isinstance(m.get("content"), str) for m in history):
            raise ProviderError("invalid_history")
        body["messages"] = [{"role": m["role"], "content": m["content"]} for m in history] + body["messages"]
        key = (self.key_reader() if self.key_reader is not None else
               read_shop_key(model_key_path(model, self.model_key_paths)))
        headers = {"Authorization": "Bearer " + key, "anthropic-version": "2023-06-01",
                   "Accept": "text/event-stream"}
        start = self.monotonic()
        extensions = ({'trace': TransportTrace(transport_trace, self.monotonic, start)}
                      if transport_trace is not None else {})
        raw_usage = {}
        parts = []
        size = 0
        try:
            manager = self.client.stream("POST", "https://api.shopaikey.com/v1/messages",
                json=body, headers=headers, extensions=extensions, timeout=httpx.Timeout(connect=header_timeout_s,
                    read=None, write=header_timeout_s, pool=header_timeout_s))
            try:
                # Connect/write/pool vẫn dùng header_timeout_s. Engine giữ hạn
                # giao chữ8s; phần chờ response header có thể tiếp tục trong drain.
                async with self.timeout_factory(header_collect_timeout_s if header_collect_timeout_s is not None else header_timeout_s):
                    response = await manager.__aenter__()
            except TimeoutError:
                raise ProviderError("header_timeout") from None
            try:
                # Chỉ gửi thời lượng, không chuyển tiếp giá trị header hoặc nội dung.
                yield StreamEvent('headers', elapsed_s=self.monotonic()-start)
                invalid = ('http_' + str(response.status_code)) if response.status_code != 200 else (
                    'not_sse' if 'text/event-stream' not in response.headers.get('content-type', '') else None)
                stopped = False
                async for line in idle_lines(response, read_idle_timeout_s, timeout_factory=self.timeout_factory):
                    if line is None:
                        invalid = invalid or 'invalid_sse'
                    if invalid or stopped:
                        continue  # L-36: dữ liệu lỗi vẫn đọc hết byte, không tự đóng sớm.
                    try:
                        if line.startswith('data:'):
                            part = line[5:].removeprefix(' ')
                            size += len(part)
                            if size > 1_000_000: raise ProviderError('sse_too_large')
                            parts.append(part)
                            continue
                        if line or not parts: continue
                        data = json.loads('\n'.join(parts)); parts, size = [], 0
                        kind = data.get('type')
                        if kind == 'error' or 'error' in data: raise ProviderError('upstream_error')
                        if kind == 'message_start': raw_usage.update(data['message'].get('usage', {}))
                        elif kind == 'message_delta':
                            raw_usage.update(data.get('usage', {}))
                            delta = data.get('delta')
                            reason = termination_reason(delta.get('stop_reason') if isinstance(delta, dict) else None, 'anthropic')
                            if reason is not None:
                                yield StreamEvent('finish', stop_reason=reason, elapsed_s=self.monotonic()-start)
                        elif kind == 'content_block_delta' and data['delta'].get('type') == 'text_delta':
                            text = data['delta']['text']
                            if not isinstance(text, str): raise ProviderError('invalid_text')
                            if text: yield StreamEvent('text', text=text, elapsed_s=self.monotonic()-start)
                        elif kind == 'message_stop':
                            stopped = True  # Đợi EOF vật lý; không đóng ngay ở dấu kết thúc JSON.
                        if kind in {'message_start', 'message_delta'} and 'input_tokens' in raw_usage:
                            usage = Usage(raw_usage['input_tokens'], raw_usage.get('output_tokens', 0),
                                raw_usage.get('cache_read_input_tokens', 0), raw_usage.get('cache_creation_input_tokens', 0))
                            yield StreamEvent('usage', usage=usage, elapsed_s=self.monotonic()-start, usage_source=kind)
                    except (ProviderError, ValueError, KeyError, TypeError, AttributeError, UnicodeError):
                        invalid = 'invalid_sse'
                        parts, size = [], 0
                if invalid: raise ProviderError(invalid)
                if not stopped: raise ProviderError('truncated_stream')
                yield StreamEvent('done', elapsed_s=self.monotonic()-start)

            finally:
                await manager.__aexit__(None, None, None)
        except asyncio.CancelledError:
            raise
        except httpx.HTTPError:
            raise ProviderError("network_error") from None
        except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
            raise ProviderError("invalid_sse") from None


    stream_with_deadlines = stream


async def idle_lines(response, timeout, *, timeout_factory=asyncio.timeout):
    """Đếm timeout theo byte nhận, không theo dòng SSE/token; không giữ nội dung trên đĩa."""
    iterator = response.aiter_bytes().__aiter__()
    pending = b''
    dropping = False
    def decode(line):
        try: return line.decode('utf-8').rstrip('\r')
        except UnicodeError: return None
    while True:
        try:
            async with timeout_factory(timeout):
                chunk = await anext(iterator)
        except StopAsyncIteration:
            if pending: yield decode(pending)
            return
        except TimeoutError:
            raise ProviderError('stream_idle_timeout') from None
        if dropping:
            if b'\n' not in chunk: continue
            chunk = chunk.split(b'\n', 1)[1]
            dropping = False
        pending += chunk
        while b'\n' in pending:
            line, pending = pending.split(b'\n', 1)
            yield decode(line) if len(line) <= 1_000_000 else None
        if len(pending) > 1_000_000:
            pending = b''
            dropping = True
            yield None  # Lỗi parse, vẫn drain byte tới EOF hoặc ba trần L-36.
