"""Test tool kiểm kê R8 (review la-brain e0349e4: 3 P2). Không cần APK thật: dexdump giả + ZIP tổng hợp.
Chạy: python3 -m pytest -q android/tools/test_r8_kiem_ke.py"""
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY))
import r8_kiem_ke as k  # noqa: E402


def lop(ten, *dong):
    return f"  Class descriptor  : '{ten}'\n    name          : 'm'\n" + "".join(f"      |0000: {d}\n" for d in dong)


def goi(dich):
    return f"invoke-virtual {{v0}}, {dich}:()V // method@0001"


def test_khop_dung_lop_khong_nhan_tien_to_trung():
    d = lop("Lvn/live/assistant/brain/ShopMessagesClientEvil;", goi("Ljava/net/URL;.openConnection")) + \
        lop("Lvn/live/assistant/giong/KetNoiWsUnrelated;", goi("Ljava/net/Socket;.connect")) + \
        lop("Lvn/live/assistant/brain/ShopMessagesClient$pump$1;", goi("Ljava/net/URL;.openConnection")) + \
        lop("Lvn/live/assistant/giong/KetNoiWs;", goi("Ljava/net/Socket;.connect"))
    g, _, _, _ = k.phan_tich(d)
    kq = {x["lop"]: x["cho_phep"] for x in g}
    assert kq["Lvn/live/assistant/brain/ShopMessagesClientEvil;"] is False
    assert kq["Lvn/live/assistant/giong/KetNoiWsUnrelated;"] is False
    assert kq["Lvn/live/assistant/brain/ShopMessagesClient$pump$1;"] is True
    assert kq["Lvn/live/assistant/giong/KetNoiWs;"] is True


def test_dns_va_network_bi_bat_reflection_native_gan_co_mu():
    d = lop("Lvn/live/assistant/X;", goi("Ljava/net/InetAddress;.getByName"), goi("Landroid/net/Network;.openConnection"),
            goi("Ljava/lang/Class;.forName"), goi("Ljava/lang/System;.loadLibrary"), goi("Ljava/lang/reflect/Method;.invoke")) + \
        lop("Lkotlin/Foo;", goi("Ljava/lang/Class;.forName"))
    g, _, _, mu = k.phan_tich(d)
    assert {x["dich"] for x in g} == {"Ljava/net/InetAddress;.getByName", "Landroid/net/Network;.openConnection"}
    assert all(not x["cho_phep"] for x in g)
    assert {(x["lop"], x["dich"]) for x in mu} >= {("Lvn/live/assistant/X;", "Ljava/lang/Class;.forName"),
                                                   ("Lvn/live/assistant/X;", "Ljava/lang/System;.loadLibrary"),
                                                   ("Lkotlin/Foo;", "Ljava/lang/Class;.forName")}
    assert [x["trong_app"] for x in mu if x["lop"] == "Lkotlin/Foo;"] == [False]


def _chay(tmp_path, apk, dump):
    gia = tmp_path / "dexdump"
    gia.write_text("#!/bin/sh\ncat " + str(dump) + "\n"); gia.chmod(0o755)
    ra = tmp_path / "ra.json"
    p = subprocess.run([sys.executable, "-I", str(DAY / "r8_kiem_ke.py"), str(apk), str(gia), str(ra)],
                       capture_output=True, text=True)
    return p.returncode, (json.loads(ra.read_text()) if ra.exists() else None)


def test_khong_co_dex_hoac_dexdump_rong_thi_khong_dat(tmp_path):
    rong = tmp_path / "rong.apk"
    with zipfile.ZipFile(rong, "w") as z:
        z.writestr("AndroidManifest.xml", "x")
    dump = tmp_path / "dump.txt"; dump.write_text("")
    assert _chay(tmp_path, rong, dump)[0] == 2
    co_dex = tmp_path / "co_dex.apk"
    with zipfile.ZipFile(co_dex, "w") as z:
        z.writestr("classes.dex", b"dex\n035")
    assert _chay(tmp_path, co_dex, dump)[0] == 2                    # dexdump không ra lớp nào


def test_ket_luan_theo_muc(tmp_path):
    apk = tmp_path / "a.apk"
    with zipfile.ZipFile(apk, "w") as z:
        z.writestr("classes.dex", b"dex\n035")
    dump = tmp_path / "dump.txt"
    dump.write_text(lop("Lvn/live/assistant/brain/ShopMessagesClient;", goi("Ljava/net/URL;.openConnection")))
    assert _chay(tmp_path, apk, dump) [0] == 0
    dump.write_text(lop("Lvn/live/assistant/brain/ShopMessagesClient;", goi("Ljava/net/URL;.openConnection")) +
                    lop("Lkotlin/Foo;", goi("Ljava/lang/Class;.forName")))
    ma, kq = _chay(tmp_path, apk, dump)
    assert ma == 3 and kq["ket_luan"] == "DAT_TINH_CON_MU"
    dump.write_text(lop("Lvn/live/assistant/X;", goi("Ljava/lang/Class;.forName")))
    ma, kq = _chay(tmp_path, apk, dump)
    assert ma == 1 and kq["ket_luan"] == "KHONG_DAT"
