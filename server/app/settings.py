"""Cài đặt chạy (T5.24, GĐ4): ghi đè lên mặc định của config.toml, lưu ở data/settings.json (quyền 0600).

Chỉ thay đổi qua /ws (message `settings_set`, websocket.md 4.17), không có endpoint riêng. File chỉ chứa các khoá
ở KHOA; không chứa key hay đường dẫn key. config.toml vẫn là mặc định: xoá một khoá = về mặc định.
"""
from __future__ import annotations

import json
import logging
import os
import stat
from pathlib import Path
from typing import Any

log = logging.getLogger("la.app")

PHIEN_BAN = 1
INHIBIT = ("suspend", "idle+suspend")
KHOA = ("tts_voice", "inhibit", "voice_commands", "light_model")
MAX_MODEL_ID = 80
MAX_VOICE_ID = 64
MAX_FILE = 4096


# ui-copy mục 16: lý do trả về là câu người dùng đọc, không lộ tên khoá (tts_voice/inhibit/voice_commands).
CAU_CAI_DAT_SAI = "Lựa chọn cài đặt chưa hợp lệ. Chọn lại rồi lưu."


def kiem_gia_tri(khoa: str, v: Any, giong: list[dict] | None, models: list[dict] | None = None) -> str | None:
    """Trả lý do sai (chuỗi) hoặc None nếu hợp lệ. `None` luôn hợp lệ: nghĩa là về mặc định của config."""
    if v is None:
        return None
    if khoa == "tts_voice":
        if not isinstance(v, str) or not 0 < len(v) <= MAX_VOICE_ID:
            return CAU_CAI_DAT_SAI
        if giong is not None and v not in {g["id"] for g in giong}:
            return "Giọng này không có trong danh sách. Chọn lại giọng."
        return None
    if khoa == "inhibit":
        return None if v is False or v in INHIBIT else CAU_CAI_DAT_SAI
    if khoa == "voice_commands":
        return None if isinstance(v, bool) else CAU_CAI_DAT_SAI
    if khoa == "light_model":                    # T4.88 / L-48: model lượt thường
        if not isinstance(v, str) or not 0 < len(v) <= MAX_MODEL_ID:
            return CAU_CAI_DAT_SAI
        if models is not None:
            m = next((x for x in models if x["id"] == v), None)
            if m is None:
                return "Model này không có trong danh sách. Chọn lại model."
            if not m["available"]:
                return "Model này chưa dùng được. Chọn model khác."
        return None
    return CAU_CAI_DAT_SAI


class SettingsStore:
    """Đọc/ghi file cài đặt. Ghi nguyên tử (file tạm 0600 cùng thư mục → fsync → os.replace).
    Không theo symlink; file phải là file thường của người dùng hiện tại, quyền 600."""

    def __init__(self, path: Path | None):
        self.path = path
        self.values: dict[str, Any] = {}     # chỉ các khoá đã ghi đè
        self.revision = 0
        self.load_error: str | None = None

    def load(self) -> None:
        self.values, self.load_error = {}, None
        if self.path is None or not self.path.exists():
            return
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW)
        except OSError as e:
            self.load_error = "unreadable"
            log.warning("Không đọc được %s: %s", self.path.name, type(e).__name__)
            return
        with os.fdopen(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
                self.load_error = "unsafe"
                log.warning("%s phải là file thường của bạn, quyền 600; bỏ qua, dùng mặc định", self.path.name)
                return
            raw = f.read(MAX_FILE + 1)
        try:
            data = json.loads(raw) if len(raw) <= MAX_FILE else None
        except ValueError:
            data = None
        vals = data.get("values") if isinstance(data, dict) and data.get("version") == PHIEN_BAN else None
        if not isinstance(vals, dict) or any(k not in KHOA or kiem_gia_tri(k, v, None) for k, v in vals.items()):
            self.load_error = "invalid"
            log.warning("%s sai định dạng; bỏ qua, dùng mặc định", self.path.name)
            return
        self.values = {k: v for k, v in vals.items() if v is not None}

    def save(self, values: dict[str, Any]) -> None:
        if self.path is None:
            raise OSError("chưa cấu hình đường dẫn cài đặt")
        d = self.path.parent
        d.mkdir(mode=0o700, parents=True, exist_ok=True)
        if d.is_symlink() or not d.is_dir():
            raise OSError("thư mục cài đặt không hợp lệ")
        tmp = d / f".{self.path.name}.{os.getpid()}.tmp"
        body = json.dumps({"version": PHIEN_BAN, "values": values}, ensure_ascii=False, indent=2).encode()
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(body)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
        self.values = dict(values)
        self.load_error = None
        self.revision += 1
