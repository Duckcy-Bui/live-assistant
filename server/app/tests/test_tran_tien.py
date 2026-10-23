"""T5.44: FakeBrain giả lập trần tiền ngày như brain thật (session._send_cost): cost trước, notice budget_80/budget_100
sau; đã chạm trần thì câu báo 0đ vẫn đọc bằng giọng trong máy (L-47). Offline, brain giả, không API."""
from .conftest import page, run_server
from .test_ws import is_tts, run


def test_gan_tran_roi_cham_tran_van_doc_duoc_va_dat_lai():
    async def t(port):
        async with page(port) as p:
            await p.hello()
            await p.send({"type": "text_in", "text": "giả lập gần trần"})
            c = await p.until_type("cost")
            assert (c["today"], c["day_cap"]) == (16000, 20000)
            n = await p.until_type("notice", code="budget_80")
            assert n["level"] == "warn" and n["message"] == "Đã tới mức cảnh báo chi phí. Phiên vẫn bật."

            await p.send({"type": "text_in", "text": "giả lập hết tiền"})
            c = await p.until(lambda m: isinstance(m, dict) and m.get("type") == "cost" and m["today"] == 20000)
            n = await p.until_type("notice", code="budget_100")
            assert n["level"] == "error" and p.got.index(c) < p.got.index(n)
            await p.until_type("state", state="budget_paused")

            # L-47: câu hỏi mới lúc chạm trần: không trả lời bằng model, câu báo vẫn có tiếng; cost 0đ rồi notice lại
            await p.send({"type": "text_in", "text": "câu hỏi lúc hết tiền"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            assert (await p.until(is_tts)).turn == turn
            done = await p.until_type("assistant_done", turn=turn)
            assert done["text"] == "Đã chạm trần tiền hôm nay. Chưa thể trả lời câu hỏi mới."
            c = await p.until(lambda m: isinstance(m, dict) and m.get("type") == "cost" and (m.get("last") or {}).get("turn") == turn)
            assert c["last"]["total_vnd"] == 0 and c["today"] == 20000
            await p.until_type("notice", code="budget_100")

            await p.send({"type": "text_in", "text": "giả lập đặt lại tiền"})
            await p.until(lambda m: isinstance(m, dict) and m.get("type") == "cost" and m["today"] == 0)
            await p.send({"type": "text_in", "text": "bình thường"})
            turn = (await p.until_type("user_text", final=True))["turn"]
            done = await p.until_type("assistant_done", turn=turn)
            assert done["text"].startswith("Mình nghe: bình thường.")
    with run_server() as (port, _app):
        run(t(port))
