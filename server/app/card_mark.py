"""T5.83: đánh dấu thẻ G2 cho câu hỏi kế tiếp (plan la-qa bench/T5.81-PLAN.md, đề xuất la-qa 15:12 ngày 23/10).

Trang (chỉ khi `?do_g2=1`) gửi `card_mark`; máy chủ cấp `marker_id` và **arm** marker đó. Lúc `user.speech_start` cấp
lượt, AppSession gọi `capture(turn)`: marker được chụp vào lượt rồi **bỏ arm** (dùng một lần, câu sau không thừa kế
nhãn). Lần speech_start sau của cùng lượt không ghi đè bản chụp. Bỏ arm khi welcome mới, mất kết nối, bắt đầu hoặc dừng
phiên. Không lưu chữ hội thoại; mã thẻ không vào prompt LLM hay khung hình, chỉ vào log lượt (`acceptance`).
"""
from __future__ import annotations

import re
import secrets
from collections import OrderedDict

ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
# 30 mã của tests/fixtures/g2/owner-turns.csv (test kiểm khớp tệp).
CARD_IDS = tuple(f"R{r}-{c}" for r in (1, 2, 3) for c in "ABCDEFGHIJ")
# Lượt phụ ngoài 30 thẻ (g2-retake bước 6, 8, 9): con trỏ sang Y, về lại X; Nghĩ kỹ; Nghĩ kĩ; thử Hủy.
AUXILIARY_IDS = ("cursor_y", "cursor_x_return", "think_ky", "think_ki", "cancel")
ACTIONS = ("mark", "clear")
KINDS = ("card", "auxiliary")
ACCEPTANCE_KEYS = ("run_id", "kind", "card_id", "auxiliary_id", "card_attempt_id", "marker_id")
_FIELDS = ("action", "kind", "run_id", "card_id", "auxiliary_id", "card_attempt_id")


def _la_id(x) -> bool:
    return isinstance(x, str) and ID_RE.fullmatch(x) is not None


def _khoa(msg: dict) -> tuple:
    """Nội dung request để so lần lặp. Giá trị không phải chuỗi ngắn/None thì request đã sai: dùng một khoá chung."""
    vals = tuple(msg.get(k) for k in _FIELDS)
    if all(v is None or (isinstance(v, str) and len(v) <= 64) for v in vals):
        return vals
    return ("invalid",)


class CardMarks:
    """Trạng thái đánh dấu thẻ của một AppSession."""

    MAX_TURNS = 512       # nhãn đã chụp theo lượt (cost muộn vẫn tìm được); buổi G2 bù khoảng 40 lượt
    MAX_REQUESTS = 256    # request_id đã thấy, để lặp lại không tạo marker mới

    def __init__(self) -> None:
        self.armed: dict | None = None
        self.by_turn: OrderedDict[int, dict | None] = OrderedDict()
        self._requests: OrderedDict[str, tuple[tuple, dict, str | None]] = OrderedDict()

    def armed_marker(self) -> str | None:
        return self.armed["marker_id"] if self.armed else None

    def disarm(self) -> None:
        self.armed = None

    def handle(self, msg: dict, active: bool) -> dict | None:
        """Phần thân `card_mark_result` ({ok, marker_id, code}); None khi request_id sai (tầng /ws báo bad_packet)."""
        rid = msg.get("request_id")
        if not _la_id(rid):
            return None
        khoa = _khoa(msg)
        cu = self._requests.get(rid)
        if cu is not None:
            # Lặp request_id: không tạo marker mới, không đổi trạng thái. Chỉ gửi lại kết quả cũ khi cùng nội dung và
            # trạng thái arm vẫn như ngay sau lần đầu; còn lại báo trùng để trang không tưởng đã arm.
            khoa_cu, kq_cu, sau_cu = cu
            if khoa == khoa_cu and self.armed_marker() == sau_cu:
                return dict(kq_cu)
            return {"ok": False, "marker_id": None, "code": "duplicate_request"}
        kq = self._xu_ly(msg, active)
        self._requests[rid] = (khoa, dict(kq), self.armed_marker())
        while len(self._requests) > self.MAX_REQUESTS:
            self._requests.popitem(last=False)
        return kq

    def _xu_ly(self, msg: dict, active: bool) -> dict:
        def loi(code: str) -> dict:
            return {"ok": False, "marker_id": None, "code": code}

        action = msg.get("action", "mark")
        if action not in ACTIONS:
            return loi("bad_action")
        if action == "clear":
            self.armed = None
            return {"ok": True, "marker_id": None, "code": None}
        kind = msg.get("kind", "card")
        if kind not in KINDS:
            return loi("bad_kind")
        card, aux = msg.get("card_id"), msg.get("auxiliary_id")
        if kind == "card":
            if card not in CARD_IDS:
                return loi("unknown_card")
            if aux is not None:
                return loi("unknown_auxiliary")
        else:
            if aux not in AUXILIARY_IDS:
                return loi("unknown_auxiliary")
            if card is not None:
                return loi("unknown_card")
        if not _la_id(msg.get("run_id")):
            return loi("bad_run_id")
        if not _la_id(msg.get("card_attempt_id")):
            return loi("bad_attempt_id")
        if not active:
            return loi("session_stopped")
        marker = "m_" + secrets.token_hex(8)
        self.armed = {"run_id": msg["run_id"], "kind": kind, "card_id": card if kind == "card" else None,
                      "auxiliary_id": aux if kind == "auxiliary" else None,
                      "card_attempt_id": msg["card_attempt_id"], "marker_id": marker}
        return {"ok": True, "marker_id": marker, "code": None}

    def capture(self, turn: int) -> dict | None:
        """Lúc user.speech_start cấp lượt: chụp marker đang arm vào lượt (một lần mỗi lượt) rồi bỏ arm.
        Trả bản chụp khi lượt vừa nhận nhãn; lượt đã chụp (kể cả UNMARKED) hoặc không có arm thì None."""
        if turn in self.by_turn:
            return None
        acc, self.armed = self.armed, None
        self.by_turn[turn] = acc
        while len(self.by_turn) > self.MAX_TURNS:
            self.by_turn.popitem(last=False)
        return dict(acc) if acc else None

    def acceptance_for(self, turn) -> dict | None:
        """Nhãn đã chụp của lượt (bản sao), None = UNMARKED."""
        if not isinstance(turn, int) or isinstance(turn, bool):
            return None
        acc = self.by_turn.get(turn)
        return dict(acc) if acc else None
