"""L-61: hook /stt qua cáp trong lifespan của server/app (mặc định tắt) và đọc [app.usb_stt]. Không mở cổng thật, không GPU:
hàm khởi động giả thay server.voice.usb_stt.start_usb_stt của la-voice."""
import asyncio

import pytest
from fastapi.testclient import TestClient

from server.app.__main__ import usb_stt_khoi_dong
from server.app.fakes import fake_factories
from server.app.ws import AppConfig, create_app


def _app(start):
    cfg = AppConfig(web_dir=None, fixtures_dir=None)
    cfg.usb_stt_start, cfg.usb_stt_port = start, 8771
    vf, bf = fake_factories()
    return create_app(cfg, vf, bf)


def test_lifespan_mo_va_dung_stt_mot_lan():
    goi = []

    async def bat_dau():
        goi.append("start")

        async def dung():
            goi.append("stop")
        return dung
    with TestClient(_app(bat_dau)) as c:
        assert goi == ["start"]
        assert c.get("/health").json()["usb_stt"] == "on"
    assert goi == ["start", "stop"]


def test_ham_dung_sync_cung_duoc():
    goi = []

    async def bat_dau():
        return lambda: goi.append("stop")
    with TestClient(_app(bat_dau)):
        pass
    assert goi == ["stop"]


def test_loi_mo_stt_khong_lam_hong_may_chu_chinh():
    async def bat_dau():
        raise OSError("cổng bận")
    with TestClient(_app(bat_dau)) as c:
        r = c.get("/health")
        assert r.status_code == 200 and r.json()["usb_stt"] == "off"


def test_tat_mac_dinh_thi_khong_dung_den():
    cfg = AppConfig(web_dir=None, fixtures_dir=None)
    assert cfg.usb_stt_start is None
    vf, bf = fake_factories()
    with TestClient(create_app(cfg, vf, bf)) as c:
        assert c.get("/health").json()["usb_stt"] == "off"


def test_doc_cau_hinh():
    assert usb_stt_khoi_dong({}, 8770) is None
    assert usb_stt_khoi_dong({"app": {"usb_stt": {"enabled": False, "port": 8771}}}, 8770) is None
    bat, cong = usb_stt_khoi_dong({"app": {"usb_stt": {"enabled": True}}}, 8770)
    assert cong == 8771 and callable(bat)
    assert usb_stt_khoi_dong({"app": {"usb_stt": {"enabled": True, "port": 9000}}}, 8770)[1] == 9000
    for sai in ({"enabled": "true"}, {"enabled": True, "port": 8770}, {"enabled": True, "port": 80},
                {"enabled": True, "port": True}, {"enabled": True, "port": "8771"}):
        with pytest.raises(ValueError):
            usb_stt_khoi_dong({"app": {"usb_stt": sai}}, 8770)


def test_config_that_mac_dinh_tat():
    import tomllib
    from pathlib import Path
    conf = tomllib.loads((Path(__file__).resolve().parents[3] / "config" / "config.toml").read_text())
    assert conf["app"]["usb_stt"] == {"enabled": False, "port": 8771}
    from server.brain.config import parse_config         # brain vẫn nhận config này (mục cấp cao không đổi)
    parse_config(conf, Path(__file__).resolve().parents[3] / "config" / "config.toml")
    assert usb_stt_khoi_dong(conf, 8770) is None


@pytest.mark.parametrize("loi", [asyncio.CancelledError, RuntimeError])
@pytest.mark.parametrize("stopper_loi", [False, True])
def test_lifespan_thoat_bang_ngoai_le_van_dung_stt_va_dat_lai_co(loi, stopper_loi):
    """P2-1 la-brain dd0aae3 trên 5f0c6da: yield nằm ngoài try/finally → lifespan thoát bằng ngoại lệ (huỷ task, lỗi)
    thì không gọi hàm dừng /stt và usb_stt_on vẫn True. Stopper lỗi cũng không được chặn phần dọn còn lại (tắt hub)."""
    goi = []

    async def bat_dau():
        async def dung():
            goi.append("stop")
            if stopper_loi:
                raise OSError("giả")
        return dung
    app = _app(bat_dau)
    hub = app.state.hub
    tat = []
    goc = hub.shutdown

    async def shutdown():
        tat.append(1)
        await goc()
    hub.shutdown = shutdown

    async def chay():
        cm = app.router.lifespan_context(app)
        await cm.__aenter__()
        assert hub.usb_stt_on is True
        try:
            await cm.__aexit__(loi, loi(), None)
        except loi:
            pass
    asyncio.run(chay())
    assert goi == ["stop"]
    assert hub.usb_stt_on is False
    assert tat == [1]
