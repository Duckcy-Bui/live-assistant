"""Chạy máy chủ Live Assistant (L-24).

    .venv/bin/python -m server.app --config config/config.toml           # module thật (mặc định)
    .venv/bin/python -m server.app --config config/config.toml --fake    # voice + brain GIẢ, không tốn tiền
    .venv/bin/python -m server.app --config config/config.toml --brain fake --tts fake   # Whisper/VAD thật, còn lại giả

Mục [app] trong config: host (chỉ được là 127.0.0.1), port (mặc định 8770), idle_timeout_s, session_ttl_s,
privacy_llm / privacy_tts (tên nơi nhận dữ liệu hiện cho người dùng; mặc định tự suy từ cấu hình).
Mục [voice] và [tts] đọc bằng VoiceConfig.from_toml (la-voice). Máy chủ chỉ nghe ở 127.0.0.1 (S2).
"""
import argparse
import logging
import sys
import tomllib
from pathlib import Path

import uvicorn

from . import protocol as P
from .wiring import WiringError, brain_factory, voice_factory, voice_meta
from .ws import AppConfig, create_app

HOST = "127.0.0.1"
EXIT_CAU_HINH = 2   # lỗi cấu hình: không tự khởi động lại
EXIT_TAM = 75       # EX_TEMPFAIL: vd chưa lấy được bảng giá (chưa có mạng); systemd thử lại


def load_config(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    if not p.is_file():
        print(f"Lỗi cấu hình: không thấy file {p}", file=sys.stderr)
        sys.exit(EXIT_CAU_HINH)
    return tomllib.loads(p.read_text())


def apply_voice_set(conf: dict, items: list[str]) -> None:
    """--voice-set khoá=giá_trị (giá trị theo cú pháp TOML; khoá có dấu chấm, vd vad.threshold_while_speaking=0.7)."""
    for item in items:
        key, sep, raw = item.partition("=")
        if not sep or not key.strip():
            print(f"Lỗi cấu hình: --voice-set cần dạng khoá=giá_trị, nhận {item!r}", file=sys.stderr)
            sys.exit(EXIT_CAU_HINH)
        try:
            value = tomllib.loads(f"v = {raw}")["v"]
        except tomllib.TOMLDecodeError:
            value = raw   # chuỗi không có ngoặc kép
        node = conf.setdefault("voice", {})
        *path, last = key.strip().split(".")
        for part in path:
            node = node.setdefault(part, {})
        node[last] = value


def usb_stt_khoi_dong(conf: dict, app_port: int):
    """L-61: đọc [app.usb_stt] (enabled mặc định false, port mặc định 8771). Trả (hàm khởi động async, cổng) hoặc None.
    Import server.voice.usb_stt (la-voice) chỉ khi bật. Cấu hình sai → ValueError (main báo lỗi cấu hình)."""
    u = (conf.get("app", {}) or {}).get("usb_stt", {}) or {}
    bat = u.get("enabled", False)
    if not isinstance(bat, bool):
        raise ValueError(f"[app.usb_stt].enabled phải là true/false, nhận {bat!r}")
    if not bat:
        return None
    cong = u.get("port", 8771)
    if isinstance(cong, bool) or not isinstance(cong, int) or not 1024 <= cong <= 65535 or cong == app_port:
        raise ValueError(f"[app.usb_stt].port phải là số nguyên 1024–65535 và khác cổng [app].port, nhận {cong!r}")

    async def bat_dau():
        from server.voice.config import VoiceConfig
        from server.voice.usb_stt import start_usb_stt
        return await start_usb_stt(VoiceConfig.from_toml(conf), port=cong)
    return bat_dau, cong


def main() -> None:
    ap = argparse.ArgumentParser(description="Live Assistant: máy chủ /ws và trang web, chỉ ở 127.0.0.1")
    ap.add_argument("--config", default=None, help="config/config.toml (L-24)")
    ap.add_argument("--fake", action="store_true", help="dùng FakeVoice + FakeBrain (không gọi API, không cần GPU)")
    ap.add_argument("--voice", choices=("fake", "real"), default=None, help="ghi đè riêng phần voice")
    ap.add_argument("--brain", choices=("fake", "real"), default=None, help="ghi đè riêng phần brain")
    ap.add_argument("--tts", default=None, help="ghi đè engine TTS của voice thật (fake|openai|gemini|piper)")
    ap.add_argument("--port", type=int, default=None, help="ghi đè [app].port")
    ap.add_argument("--speed", type=float, default=1.0, help="tốc độ của voice/brain giả (chỉ để thử)")
    ap.add_argument("--voice-set", action="append", default=[], metavar="KHOÁ=GIÁ_TRỊ",
                    help="ghi đè [voice] khi đo, vd half_duplex=false, vad_trace_path=\"data/traces/duplex-A.jsonl\"")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

    conf = load_config(args.config)
    apply_voice_set(conf, args.voice_set)
    app_cfg = conf.get("app", {})
    host = app_cfg.get("host", HOST)
    if host != HOST:
        print(f"Lỗi cấu hình: [app].host phải là {HOST} (S2), đang là {host!r}", file=sys.stderr)
        sys.exit(EXIT_CAU_HINH)
    port = args.port or int(app_cfg.get("port", 8770))
    voice_conf = conf.get("voice", {})
    end_of_turn_ms = int(voice_conf.get("end_of_turn_silence_ms", 5000))
    voice_kind = args.voice or ("fake" if args.fake else "real")
    brain_kind = args.brain or ("fake" if args.fake else "real")
    try:
        vf = voice_factory(voice_kind, speed=args.speed, end_of_turn_ms=end_of_turn_ms, tts_engine=args.tts,
                           conf=conf)
        bf = brain_factory(brain_kind, speed=args.speed, conf=conf, config_path=args.config)
        meta = voice_meta(voice_kind, conf=conf, tts_engine=args.tts)
    except WiringError as e:
        print(f"Lỗi cấu hình: {e}", file=sys.stderr)
        # Mã thoát cho systemd (ops/live-assistant.service): 75 = lỗi tạm, được khởi động lại; 2 = sửa cấu hình rồi chạy lại.
        sys.exit(EXIT_TAM if e.retryable else EXIT_CAU_HINH)

    # Tên nơi nhận dữ liệu hiện ở màn hình đầu (ui-copy mục 1); chủ dự án ghi đè được ở [app].
    llm = "không gửi ra ngoài (chế độ giả)" if brain_kind == "fake" else "ShopAIKey (Claude)"
    # T5.91: end_of_turn_ms để dải trạng thái nói đúng số giây chờ chốt câu (cùng khoá voice thật/giả đọc).
    cfg = AppConfig(port=port, health=meta["health"], features={"barge_in": meta["barge_in"], "end_of_turn_ms": end_of_turn_ms},
                    privacy={"llm": app_cfg.get("privacy_llm", llm), "tts": app_cfg.get("privacy_tts", meta["tts"]),
                             "tts_mode": meta.get("tts_mode")},   # T5.74: shop | local | fake | null
                    fixtures_dir=AppConfig.fixtures_dir if voice_kind == "fake" else None)
    # T5.17 (L-34): [app].inhibit = "suspend" (mặc định: chỉ chặn tự ngủ) | "idle+suspend" (chặn cả tự khoá) | false.
    che_do = app_cfg.get("inhibit", "suspend")
    if che_do is True:
        che_do = "suspend"
    if che_do is not False:
        from .inhibit import default_inhibit_cmd
        try:
            cfg.inhibit_cmd = default_inhibit_cmd(che_do)
            cfg.inhibit_mode = che_do
        except ValueError as e:
            print(f"Lỗi cấu hình: {e}", file=sys.stderr)
            sys.exit(EXIT_CAU_HINH)
    # T5.24: cài đặt chạy ghi đè config.toml, lưu ở data/settings.json (0600). Mặc định lấy từ config.
    from .ws import REPO
    cfg.settings_path = Path(app_cfg.get("settings_path", REPO / "data" / "settings.json")).expanduser()
    # T5.50: log từng lượt (không có chữ hội thoại) cho QA; [app].turn_log_dir = "" để tắt.
    tl = app_cfg.get("turn_log_dir", str(REPO / "data" / "logs"))
    cfg.turn_log_dir = Path(tl).expanduser() if isinstance(tl, str) and tl else None
    # T5.56: sự kiện sức khoẻ (khởi động, nối lại, phiên, lỗi) cho dùng nhiều ngày; [app].health_log_dir = "" để tắt.
    hl = app_cfg.get("health_log_dir", str(REPO / "data" / "logs"))
    cfg.health_log_dir = Path(hl).expanduser() if isinstance(hl, str) and hl else None
    # T5.65: nhật ký dùng thử (chủ dự án tự bấm trên trang); [app].trial_log_dir = "" để tắt.
    tr = app_cfg.get("trial_log_dir", str(REPO / "data" / "logs"))
    cfg.trial_log_dir = Path(tr).expanduser() if isinstance(tr, str) and tr else None
    vc = conf.get("brain", {}).get("policy", {}).get("voice_commands", False)
    lm = conf.get("brain", {}).get("policy", {}).get("light_model")
    cfg.settings_defaults = {"tts_voice": None, "voice_commands": vc is True,
                             "light_model": lm if isinstance(lm, str) else None}   # T4.88: mặc định theo config
    lenh_thu = app_cfg.get("inhibit_test_cmd")      # chỉ để test: lệnh giả thay gnome-session-inhibit/systemd-inhibit
    if lenh_thu is not None:
        if not (isinstance(lenh_thu, list) and lenh_thu and all(isinstance(x, str) for x in lenh_thu)):
            print("Lỗi cấu hình: [app].inhibit_test_cmd phải là danh sách chuỗi", file=sys.stderr)
            sys.exit(EXIT_CAU_HINH)
        cfg.inhibit_cmd_for = lambda _mode: list(lenh_thu)
        if cfg.inhibit_cmd is not None:
            cfg.inhibit_cmd = list(lenh_thu)
    # T4.39: chất lượng JPEG khung gửi lên (trang lấy từ welcome.frame.jpeg_quality).
    q = app_cfg.get("jpeg_quality", cfg.frame["jpeg_quality"])
    if isinstance(q, bool) or not isinstance(q, (int, float)) or not 0.5 <= q <= 1.0:
        print(f"Lỗi cấu hình: [app].jpeg_quality phải là số trong 0.5–1.0, nhận {q!r}", file=sys.stderr)
        sys.exit(EXIT_CAU_HINH)
    cfg.frame = {**cfg.frame, "jpeg_quality": float(q)}
    # T4.73: cạnh dài tối đa của khung gửi lên. Mặc định 1280; tối đa 1456 = ảnh 16:9 vừa mức Standard của
    # Haiku 4.5 (≤1568 px và ≤1568 token ảnh ⌈w/28⌉×⌈h/28⌉; 1456×819 = 1560 token). Lớn hơn thì API tự thu nhỏ.
    canh = app_cfg.get("max_edge", cfg.frame["max_edge"])
    if isinstance(canh, bool) or not isinstance(canh, int) or not 640 <= canh <= 1456:
        print(f"Lỗi cấu hình: [app].max_edge phải là số nguyên trong 640–1456, nhận {canh!r}", file=sys.stderr)
        sys.exit(EXIT_CAU_HINH)
    cfg.frame = {**cfg.frame, "max_edge": canh}
    # T5.4: token cho bin/la-ctl (phím tắt GNOME); file quyền 600, tạo lần đầu.
    cfg.control_token_path = Path(app_cfg.get("control_token_path", "~/.config/live-assistant/control-token")).expanduser()
    for k in ("idle_timeout_s", "session_ttl_s", "hello_timeout_s"):
        if k in app_cfg:
            setattr(cfg, k, float(app_cfg[k]))
    # L-61: /stt qua cáp, mặc định tắt
    try:
        usb = usb_stt_khoi_dong(conf, port)
    except ValueError as e:
        print(f"Lỗi cấu hình: {e}", file=sys.stderr)
        sys.exit(EXIT_CAU_HINH)
    if usb is not None:
        cfg.usb_stt_start, cfg.usb_stt_port = usb
    app = create_app(cfg, vf, bf)
    print(f"Live Assistant (voice={voice_kind}{'/tts=' + args.tts if args.tts else ''}, brain={brain_kind}): "
          f"http://{HOST}:{port}/", flush=True)
    uvicorn.run(app, host=HOST, port=port, log_level="warning",
                ws_max_size=P.MAX_FRAME_BYTES + 1024, ws_ping_interval=None)


if __name__ == "__main__":
    main()
