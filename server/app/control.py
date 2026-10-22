"""Endpoint điều khiển cho phím tắt GNOME (T5.4): POST /control, chỉ từ chương trình trong máy (bin/la-ctl).

Bảo mật:
- token ngẫu nhiên trong file quyền 600 (thư mục 700) dưới ~/.config/live-assistant/, tạo lần đầu chạy;
  không bao giờ in, ghi log hay gửi xuống trang;
- token gửi bằng header X-LA-Control-Token, so bằng hmac.compare_digest;
- từ chối mọi request có Origin hoặc Sec-Fetch-Site (tức là từ trình duyệt): trang web lạ không gửi lệnh vào 127.0.0.1 được;
- Host phải đúng 127.0.0.1:<port> (chống DNS rebinding).
"""
from __future__ import annotations

import errno
import hmac
import logging
import os
import secrets
import stat
from pathlib import Path

log = logging.getLogger("la.app")

TOKEN_HEADER = "X-LA-Control-Token"
DEFAULT_TOKEN_PATH = Path("~/.config/live-assistant/control-token").expanduser()

TARGETS = {"listen": ("toggle", "pause", "resume"), "vision": ("toggle", "pause", "resume"), "rechoose": (None,)}


class TokenError(RuntimeError):
    pass


def _check_dir(d: Path) -> None:
    st = os.lstat(d)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise TokenError(f"{d} phải là thư mục thật, không phải symlink")
    if st.st_uid != os.getuid():
        raise TokenError(f"{d} không thuộc người dùng hiện tại")
    if st.st_mode & 0o077:
        raise TokenError(f"{d} có quyền {oct(st.st_mode & 0o777)}, cần 700. Chạy: chmod 700 {d}")


def read_token_file(path: Path) -> str:
    """Đọc token an toàn: không theo symlink (O_NOFOLLOW), phải là file thường, đúng chủ, quyền 600."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as e:
        if e.errno == errno.ELOOP:
            raise TokenError(f"{path} là symlink; cần file thường quyền 600") from None
        raise
    with os.fdopen(fd, "r") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise TokenError(f"{path} không phải file thường")
        if st.st_uid != os.getuid():
            raise TokenError(f"{path} không thuộc người dùng hiện tại")
        if st.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise TokenError(f"{path} có quyền {oct(st.st_mode & 0o777)}, cần 600. Chạy: chmod 600 {path}")
        token = f.read(4096).strip()
    if len(token) < 32:
        raise TokenError(f"{path} không chứa token hợp lệ")
    return token


def ensure_token(path: Path = DEFAULT_TOKEN_PATH) -> str:
    """Đọc token; chưa có thì tạo (thư mục 700, file 600, O_EXCL|O_NOFOLLOW). Symlink hoặc quyền lỏng thì từ chối."""
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    _check_dir(path.parent)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_urlsafe(32) + "\n")
    return read_token_file(path)


def check_request(headers, token: str | None, port: int) -> tuple[int, str] | None:
    """Trả (mã HTTP, lý do) nếu phải từ chối, None nếu cho qua. Không đưa token vào lý do."""
    if token is None:
        return 503, "Điều khiển bằng phím tắt đang tắt (thiếu file token hợp lệ)."
    if "origin" in headers or "sec-fetch-site" in headers:
        return 403, "Không nhận lệnh từ trình duyệt."
    if headers.get("host") != f"127.0.0.1:{port}":
        return 403, "Host không hợp lệ."
    got = headers.get(TOKEN_HEADER.lower())
    if not got:
        return 401, "Thiếu token."
    if not hmac.compare_digest(got.encode(), token.encode()):
        return 403, "Token sai."
    return None


def parse_command(body: object) -> tuple[str, str | None] | None:
    if not isinstance(body, dict):
        return None
    target, action = body.get("target"), body.get("action")
    # Kiểm kiểu trước khi tra dict: list/dict không băm được sẽ gây lỗi 500.
    if not isinstance(target, str) or not (action is None or isinstance(action, str)):
        return None
    if target not in TARGETS or action not in TARGETS[target]:
        return None
    return target, action
