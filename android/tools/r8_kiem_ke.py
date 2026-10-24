#!/usr/bin/env python3
"""Kiểm kê đường mạng trong DEX của một APK (lead 11:21, điều kiện mạng 10:42 dạng (B) cho bản phát hành/A4).

Chạy `dexdump -d` trên mọi classes*.dex, tìm:
  - mọi lời gọi (invoke-*) tới API mạng (URL, URLConnection/HttpURLConnection, Socket/ServerSocket/DatagramSocket,
    kênh NIO, SocketFactory, WebView, OkHttp, Cronet/android.net.http, DownloadManager, java.net.http) kèm lớp + hàm gọi;
  - mọi chuỗi hằng (const-string) có dạng URL http(s):// hoặc địa chỉ IPv4.
Đối chiếu với danh sách cho phép: chỉ ShopMessagesClient (https://api.shopaikey.com/v1/messages) và KetNoiWs (127.0.0.1:8771).
Không chạy app, không mạng. Cách dùng: python3 -I r8_kiem_ke.py <apk> <dexdump> <tệp_json_ra>
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

MANG = [
    "Ljava/net/URL;", "Ljava/net/URLConnection;", "Ljava/net/HttpURLConnection;", "Ljavax/net/ssl/HttpsURLConnection;",
    "Ljava/net/Socket;", "Ljava/net/ServerSocket;", "Ljava/net/DatagramSocket;", "Ljava/net/MulticastSocket;",
    "Ljava/net/InetSocketAddress;", "Ljava/nio/channels/SocketChannel;", "Ljava/nio/channels/DatagramChannel;",
    "Ljava/nio/channels/ServerSocketChannel;", "Ljavax/net/SocketFactory;", "Ljavax/net/ssl/SSLSocketFactory;",
    "Ljavax/net/ssl/SSLSocket;", "Landroid/webkit/WebView;", "Lokhttp3/", "Lcom/android/okhttp/", "Landroid/net/http/",
    "Lorg/chromium/net/", "Landroid/app/DownloadManager;", "Ljava/net/http/",
    # review la-brain e0349e4: DNS và đường mạng của Android
    "Ljava/net/InetAddress;", "Ljava/net/Inet4Address;", "Ljava/net/Inet6Address;", "Landroid/net/Network;",
    "Landroid/net/SSLCertificateSocketFactory;", "Landroid/net/ConnectivityManager;.bindProcessToNetwork",
]
# Lời gọi làm kiểm tĩnh mù (reflection, native, nạp mã động): trong mã app → không đạt; trong thư viện → "chưa phân tích"
MU = [
    "Ljava/lang/Class;.forName", "Ljava/lang/reflect/Method;.invoke", "Ljava/lang/reflect/Constructor;.newInstance",
    "Ljava/lang/System;.loadLibrary", "Ljava/lang/System;.load", "Ljava/lang/Runtime;.loadLibrary", "Ljava/lang/Runtime;.load",
    "Ljava/lang/Runtime;.exec", "Ljava/lang/ProcessBuilder;", "Ldalvik/system/DexClassLoader;", "Ldalvik/system/PathClassLoader;",
    "Ldalvik/system/InMemoryDexClassLoader;", "Ljava/lang/ClassLoader;.loadClass",
]
APP = "Lvn/live/assistant/"
# (lớp gọi — đúng lớp hoặc lớp con "$", tiền tố đích) được phép
CHO_PHEP_GOI = [
    ("Lvn/live/assistant/brain/ShopMessagesClient", "Ljava/net/URL;"),
    ("Lvn/live/assistant/brain/ShopMessagesClient", "Ljava/net/URLConnection;"),
    ("Lvn/live/assistant/brain/ShopMessagesClient", "Ljava/net/HttpURLConnection;"),
    ("Lvn/live/assistant/giong/KetNoiWs", "Ljava/net/Socket;"),
    ("Lvn/live/assistant/giong/KetNoiWs", "Ljava/net/InetSocketAddress;"),
    # kiểm loopback sau khi nối: Socket.getInetAddress().isLoopbackAddress() (không tra DNS)
    ("Lvn/live/assistant/giong/KetNoiWs", "Ljava/net/InetAddress;.isLoopbackAddress"),
    # LOOPBACK = InetAddress.getByAddress(127.0.0.1 dạng byte): dựng địa chỉ từ byte, không tra DNS
    ("Lvn/live/assistant/giong/KetNoiWs", "Ljava/net/InetAddress;.getByAddress"),
]
CHO_PHEP_CHUOI = {
    ("Lvn/live/assistant/brain/ShopMessagesClient", "https://api.shopaikey.com/v1/messages"),
    # kiểm endpoint lúc dựng client: chỉ cho https://api.shopaikey.com hoặc fixture http://127.0.0.1 (test JVM), không gọi
    ("Lvn/live/assistant/brain/ShopMessagesClient", "127.0.0.1"),
    ("Lvn/live/assistant/giong/KetNoiWs", "127.0.0.1"),
}
URL_RE = re.compile(r"https?://[^\s\"]+|\b(?:\d{1,3}\.){3}\d{1,3}\b")


def dung_lop(lop, goc):
    """Đúng lớp `goc` hoặc lớp con của nó (goc$...), không nhận lớp khác chỉ trùng tiền tố (vd ShopMessagesClientEvil)."""
    return lop == goc + ";" or lop.startswith(goc + "$")


def cho_phep_goi(lop, dich):
    return any(dung_lop(lop, a) and dich.startswith(b) for a, b in CHO_PHEP_GOI)


def cho_phep_chuoi(lop, s):
    return any(dung_lop(lop, a) and s == b for a, b in CHO_PHEP_CHUOI)


def phan_tich(dump: str):
    goi, chuoi, lop_mang, mu = [], [], set(), []
    lop = ham = None
    for dong in dump.splitlines():
        m = re.match(r"\s*Class descriptor\s*:\s*'(L[^']+;)'", dong)
        if m:
            lop = m.group(1)
            if any(lop.startswith(p) for p in ("Lokhttp3/", "Lcom/android/okhttp/", "Lorg/chromium/net/")):
                lop_mang.add(lop)
            continue
        m = re.match(r"\s*name\s*:\s*'([^']+)'", dong)
        if m and lop:
            ham = m.group(1)
            continue
        m = re.search(r"invoke-[a-z/-]+ \{[^}]*\}, (L[^;]+;)\.([^:]+):", dong)
        if m and lop:
            dich = f"{m.group(1)}.{m.group(2)}"
            if any(dich.startswith(p) for p in MANG):
                goi.append({"lop": lop, "ham": ham, "dich": dich, "cho_phep": cho_phep_goi(lop, dich)})
            elif any(dich.startswith(p) for p in MU):
                mu.append({"lop": lop, "ham": ham, "dich": dich, "trong_app": lop.startswith(APP)})
            continue
        m = re.search(r'const-string(?:/jumbo)? v\d+, "(.*)" // string@', dong)
        if m and lop:
            for u in URL_RE.findall(m.group(1)):
                chuoi.append({"lop": lop, "ham": ham, "chuoi": u, "cho_phep": cho_phep_chuoi(lop, u)})
    return goi, chuoi, sorted(lop_mang), mu


def main():
    apk, dexdump, ra = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(apk) as z:
        dex = sorted(n for n in z.namelist() if re.fullmatch(r"classes\d*\.dex", n))
        # Không có DEX hoặc dexdump không ra lớp nào: lỗi, không được tự ĐẠT vì danh sách rỗng
        if not dex:
            print("LỖI: APK không có classes*.dex"); sys.exit(2)
        goi, chuoi, lop_mang, mu, so_lop = [], [], [], [], 0
        for n in dex:
            p = Path(tmp) / n
            p.write_bytes(z.read(n))
            out = subprocess.run([dexdump, "-d", str(p)], capture_output=True, text=True, check=True).stdout
            k = len(re.findall(r"Class descriptor\s*:", out))
            if k == 0:
                print(f"LỖI: dexdump không đọc ra lớp nào trong {n}"); sys.exit(2)
            so_lop += k
            g, c, l, m = phan_tich(out)
            goi += [dict(x, dex=n) for x in g]; chuoi += [dict(x, dex=n) for x in c]; lop_mang += l
            mu += [dict(x, dex=n) for x in m]
    # gộp trùng (cùng lớp/hàm/đích)
    def gop(ds, k):
        seen, kq = {}, []
        for x in ds:
            key = (x["lop"], x["ham"], x[k])
            if key in seen: seen[key]["so_lan"] += 1
            else: seen[key] = dict(x, so_lan=1); kq.append(seen[key])
        return kq
    goi, chuoi = gop(goi, "dich"), gop(chuoi, "chuoi")
    # Chuỗi URL/IP ngoài danh sách trong lớp KHÔNG có lời gọi mạng nào (thông điệp lỗi/tài liệu của thư viện): ghi
    # "chi_chuoi", không tính lỗi. Nằm trong lớp có gọi mạng thì tính là ngoài danh sách.
    lop_goi = {x["lop"] for x in goi}
    for x in chuoi:
        if not x["cho_phep"]:
            x["chi_chuoi"] = x["lop"] not in lop_goi
    ngoai = [x for x in goi if not x["cho_phep"]] + [x for x in chuoi if not x["cho_phep"] and not x["chi_chuoi"]]
    mu = gop(mu, "dich")
    mu_app = [x for x in mu if x["trong_app"]]
    ngoai += mu_app
    kq = {
        "apk": apk.name, "apk_sha256": hashlib.sha256(apk.read_bytes()).hexdigest(), "dex": dex,
        "so_lop": so_lop, "goi_mang": goi, "chuoi_url_ip": chuoi, "lop_thu_vien_mang": sorted(set(lop_mang)),
        "mu_tinh_trong_app": mu_app, "mu_tinh_thu_vien": [x for x in mu if not x["trong_app"]],
        "ngoai_danh_sach": len(ngoai) + len(set(lop_mang)),
        # DAT chỉ khi không có gì ngoài danh sách VÀ không còn chỗ mù tĩnh; chỉ còn mù trong thư viện → DAT_TINH_CON_MU
        "ket_luan": "KHONG_DAT" if ngoai or lop_mang else ("DAT_TINH_CON_MU" if mu else "DAT"),
        "gioi_han": "Kiểm tĩnh theo lớp/hàm gọi; không theo dòng dữ liệu tới endpoint; reflection/native/nạp mã động trong "
                    "thư viện được liệt kê ở mu_tinh_thu_vien, chưa phân tích.",
    }
    ra.write_text(json.dumps(kq, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"{kq['ket_luan']}: {so_lop} lớp, {len(goi)} chỗ gọi API mạng, {len(mu_app)} chỗ reflection/native trong app, "
          f"{len(kq['mu_tinh_thu_vien'])} trong thư viện (chưa phân tích), {len(chuoi)} chuỗi URL/IP "
          f"({sum(1 for x in chuoi if x.get('chi_chuoi'))} chỉ là chuỗi trong lớp không gọi mạng), {kq['ngoai_danh_sach']} ngoài danh sách")
    for x in goi:
        print(f"  GỌI: {x['lop']}->{x['ham']}: {x['dich']} ×{x['so_lan']}")
    for x in chuoi:
        print(f"  CHUỖI{' (chỉ chuỗi)' if x.get('chi_chuoi') else ''}: {x['lop']}->{x['ham']}: {x['chuoi']}")
    for x in ngoai:
        print(f"  NGOÀI: {x['lop']}->{x['ham']}: {x.get('dich') or x.get('chuoi')}")
    for x in kq["mu_tinh_thu_vien"]:
        print(f"  MÙ (thư viện): {x['lop']}->{x['ham']}: {x['dich']} ×{x['so_lan']}")
    sys.exit({"DAT": 0, "DAT_TINH_CON_MU": 3}.get(kq["ket_luan"], 1))


if __name__ == "__main__":
    main()
