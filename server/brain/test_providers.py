import io
import json
import unittest
from decimal import Decimal
from unittest.mock import patch

from server.brain.providers import ProviderError, Usage, parse_stream, request_body, stream, sse_data
from server.brain.costs import estimate


def wire(*events):
    return io.BytesIO(b"".join(b"data: " + (e if isinstance(e, str) else json.dumps(e)).encode()
                              + b"\r\n\r\n" for e in events))


class ProviderTests(unittest.TestCase):
    def test_anthropic_usage_is_cumulative_not_added(self):
        events = list(parse_stream(wire(
            {"type": "message_start", "message": {"usage": {"input_tokens": 10, "output_tokens": 1,
             "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30}}},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Xin chào"}},
            {"type": "message_delta", "usage": {"output_tokens": 5}},
            {"type": "message_stop"}), "anthropic"))
        self.assertEqual([e.text for e in events if e.kind == "text"], ["Xin chào"])
        self.assertEqual([e.usage for e in events if e.kind == "usage"][-1], Usage(10, 5, 30, 20))
        self.assertEqual(events[-1].kind, "done")

    def test_openai_final_usage_without_choices_and_cached_subset(self):
        events = list(parse_stream(wire(
            {"choices": [{"delta": {"role": "assistant", "content": ""}}]},
            {"choices": [{"delta": {"content": "chào"}}]},
            {"choices": [], "usage": {"prompt_tokens": 100, "completion_tokens": 4,
             "prompt_tokens_details": {"cached_tokens": 25}}}, "[DONE]"), "openai"))
        self.assertEqual(events[-2].usage, Usage(75, 4, 25))
        self.assertEqual(sum(e.kind == "text" for e in events), 1)

    def test_multiline_and_comments(self):
        self.assertEqual(list(sse_data(io.BytesIO(b': ping\ndata: {\ndata: "x": 1}\n\n'))), ['{\n"x": 1}'])

    def test_missing_usage_stays_missing(self):
        events = list(parse_stream(wire("[DONE]"), "openai"))
        self.assertTrue(all(e.usage is None for e in events))

    def test_truncated_stream_raises(self):
        with self.assertRaises(ProviderError):
            list(parse_stream(wire({"choices": []}), "openai"))

    def test_errors_do_not_echo_upstream(self):
        for event in ({"error": {"message": "sensitive-value"}}, ["sensitive-value"], "{bad"):
            with self.assertRaises(ProviderError) as ctx:
                list(parse_stream(wire(event), "openai"))
            self.assertNotIn("sensitive-value", str(ctx.exception))

    def test_invalid_usage(self):
        for value in (-1, True, 1.5):
            with self.assertRaises(ProviderError):
                Usage(value, 1)

    def test_body_streaming_single_image_no_cache_opt_in(self):
        for protocol in ("anthropic", "openai"):
            body = request_body(protocol, "m", "p", image=b"fixture", system="s")
            self.assertTrue(body["stream"])
            self.assertEqual(len(body["messages"][-1]["content"]), 2)
            self.assertNotIn("cache_control", json.dumps(body))

    def test_cost_cache_and_adjustment(self):
        rate = {"quotaType": 0, "input": 4, "completion": 20, "cacheRead": 0.4, "cacheWrite": 5}
        c = estimate(Usage(1000, 100, 200, 300), rate, adjustment=0.5)
        self.assertEqual(Decimal(c["credit_usd"]), Decimal("0.00379"))
        self.assertEqual(Decimal(c["vnd"]), Decimal("12.3175"))
        rate["cacheWrite"] = None
        self.assertIsNone(estimate(Usage(1, 1, 0, 1), rate))

    def test_http_error_body_is_not_read_or_logged(self):
        import urllib.error
        response = io.BytesIO(b"secret body")
        err = urllib.error.HTTPError("https://api.shopaikey.com", 401, "sensitive", {}, response)
        with patch("pathlib.Path.read_text", return_value="dummy"), patch("urllib.request.OpenerDirector.open", side_effect=err):
            with self.assertRaisesRegex(ProviderError, "^HTTP 401$"):
                list(stream("anthropic", "m", "p"))
        self.assertTrue(response.closed)


if __name__ == "__main__":
    unittest.main()
