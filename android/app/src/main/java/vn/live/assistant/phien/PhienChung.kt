package vn.live.assistant.phien

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import vn.live.assistant.chup.ChupManHinhService
import vn.live.assistant.chup.KhungNoi
import vn.live.assistant.chup.TrangThai
import vn.live.assistant.bimat.KeystoreAesGcm
import vn.live.assistant.bimat.KhoKey
import vn.live.assistant.brain.AndroidBrainClock
import vn.live.assistant.brain.BudgetLedger
import vn.live.assistant.brain.ShopMessagesClient
import vn.live.assistant.brain.SqliteLedgerStore
import vn.live.assistant.caidat.CoPromptHoSo
import vn.live.assistant.caidat.KhoCaiDatAndroid
import vn.live.assistant.caidat.PromptHoSo
import vn.live.assistant.caidat.chonPromptHoSo
import java.util.UUID
import java.util.concurrent.Executors
import vn.live.assistant.giong.BoNhanDang
import vn.live.assistant.giong.BoNhanDangAndroid
import vn.live.assistant.giong.CauHinhNghe
import vn.live.assistant.giong.ChonDuongNghe
import vn.live.assistant.giong.KhoaNhanDang
import vn.live.assistant.giong.MicAndroid
import vn.live.assistant.giong.PhienNgheCap
import vn.live.assistant.giong.thuCapAndroid
import vn.live.assistant.giong.HenGioAndroid
import vn.live.assistant.giong.MayDocAndroid
import vn.live.assistant.giong.MayGoi
import vn.live.assistant.giong.NhanDangAndroid
import vn.live.assistant.giong.SuKienNhan
import vn.live.assistant.giong.SuKienTai
import vn.live.assistant.giong.TrangThaiGiong

/**
 * Một phiên cho cả process: màn hình chính, khung nổi và thông báo của service chụp dùng chung trạng thái này. Chỉ gọi
 * trên luồng chính. Tạo lần đầu từ MainActivity bằng applicationContext.
 */
object PhienChung {
    private const val TAG = "LA-A3"
    private val _tt = MutableStateFlow(TrangThaiPhien())
    val trangThai: StateFlow<TrangThaiPhien> = _tt
    private var dieu: DieuPhien? = null
    private var nhanDang: NhanDangAndroid? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)

    fun khoiTao(ctx: Context) {
        if (dieu != null) return
        val app = ctx.applicationContext
        // CongDoc của la-voice (T2): chọn giọng vi offline, làm nóng engine rồi mới SanSang; không có giọng/lỗi thì báo ngay.
        val (may, _) = MayDocAndroid.taoCong(app) { t ->
            when (t) {
                is TrangThaiGiong.SanSang -> gui(SuKien.GiongDoc(true))
                TrangThaiGiong.KhongCoGiongOffline, is TrangThaiGiong.Loi -> gui(SuKien.GiongDoc(false))
                TrangThaiGiong.DangKhoiTao -> {}
            }
        }
        val bo: BoNhanDang = try {
            BoNhanDangAndroid(app)
        } catch (e: Exception) {
            // Máy không có bộ nhận dạng trên máy: kiemGoi sẽ báo KHONG_HO_TRO nên PhienNghe không được bật.
            Log.w(TAG, "không tạo được bộ nhận dạng trên máy: ${e.javaClass.simpleName}")
            object : BoNhanDang {
                override var nghe: ((SuKienNhan) -> Unit)? = null
                override fun batDau() { nghe?.invoke(SuKienNhan.Loi("language_not_supported")) }
                override fun dung() {}
            }
        }
        dieu = DieuPhien(may, taoNguonShop(app), SystemClock::elapsedRealtime, bo, HenGioAndroid,
            dungChiaSe = { ChupManHinhService.dung() }, trangThai = _tt, nhatKy = { Log.i(TAG, it) },
            nguonMau = TraLoiMau(HenGioAndroid),
            // L-61 (la-voice faf6525): thử cáp tới /stt 127.0.0.1:8771 (adb reverse sang PC, token trong files/), được thì
            // Whisper trên PC, không thì Google trên máy; mất cáp tự về Google. Đường thật báo về phiên để hiện nhãn.
            taoNguonNghe = { may, guiLuot, bao ->
                ChonDuongNghe(HenGioAndroid,
                    thuCap = thuCapAndroid(app) { "chung" },
                    taoCap = { kenh, mat ->
                        PhienNgheCap(kenh, MicAndroid(), HenGioAndroid, CauHinhNghe(), guiLuot, bao, KhoaNhanDang.CHUNG, mat,
                            chuDangNghe = { gui(SuKien.ChuDangNghe(it)) })   // chữ đang nghe qua cáp: chỉ trên màn
                    },
                    may = may,
                    baoDuong = { d, lyDo -> Log.i(TAG, "duong_nghe ${d.name} ly_do=$lyDo"); gui(SuKien.DuongDoi(d, lyDo)) },
                    dangCoDoan = { may.dangCoDoan })
            })
        nhanDang = NhanDangAndroid(app)
        // Nguồn hình theo service thật: bắt đầu khi service đã chụp, dừng khi service dừng (người dùng, Android, Dừng phiên).
        scope.launch {
            TrangThai.soDo.map { it.dangChup }.distinctUntilChanged().collect {
                gui(if (it) SuKien.ChiaSeBatDau else SuKien.ChiaSeDung)
            }
        }
        // Nhật ký trạng thái gọn (không có chữ): mỗi lần một trong các trường dưới đổi
        scope.launch {
            _tt.map { "phien=${it.phien} nghe=${it.nghe} luot=${it.luot} chia_se=${it.chiaSe} goi=${it.goi.trangThai} giong=${it.giong} mic=${it.coMic} khung_noi=${it.khungNoi}" }
                .distinctUntilChanged().collect { Log.i(TAG, it) }
        }
        // FGS microphone khi phiên chạy và có micro; chỉ khởi động lúc app ở trước (người dùng vừa bấm).
        scope.launch {
            _tt.map { it.phien == Phien.DANG_CHAY && it.coMic }.distinctUntilChanged().collect { if (it) PhienService.batDau(app) }
        }
        kiemGoi()
        capNhatQuyen(app)
    }

    /**
     * Câu hỏi nói đi qua client brain: sổ tiền SQLite trong app (trần 5.000đ/ngày + 7.000đ/giờ luôn bật), hồ sơ Chung,
     * Haiku 5.5, 240 token, khung của phần đang chia sẻ. Chưa có màn key (chờ GO-request) nên keyProvider báo lỗi →
     * key_unavailable, 0đ, chưa gửi; app cũng chưa có INTERNET. Sổ không mở được thì mọi lượt báo lỗi, không gửi.
     */
    private fun taoNguonShop(app: Context): NguonTraLoi {
        val chinh = Handler(Looper.getMainLooper())
        val chayChinh: (() -> Unit) -> Unit = { chinh.post(it) }
        val nen = Executors.newSingleThreadExecutor { r -> Thread(r, "la-a3-tra-loi").apply { isDaemon = true } }
        return try {
            val hoSo = CauHinhTraLoi.hoSo(app.assets.open("profiles/catalog.json").use { String(it.readBytes(), Charsets.UTF_8) }).get()
            val ledger = BudgetLedger(SqliteLedgerStore(app), AndroidBrainClock())
            NguonShop(
                taoClient = {
                    // Key giải mã ở luồng của client, chỉ sau khi đã giữ chỗ (client brain gọi keyProvider sau reserve).
                    // Chưa có key / không giải mã được → key_unavailable, 0đ, chưa gửi.
                    ShopMessagesClient(keyProvider = { khoKey(app).doc() ?: throw IllegalStateException() },
                        notice = { chayChinh { gui(SuKien.TienChuaRo) } })
                },
                ledger = ledger, hoSo = hoSo, gia = CauHinhTraLoi.GIA_HAIKU_55,
                layHoSo = {
                    chonPromptHoSo(hoSo, CoPromptHoSo.docTep(app.filesDir.toPath()),
                        { KhoCaiDatAndroid(app).doc() },
                        { PromptHoSo.doc(app.assets.open(PromptHoSo.ASSET).use { String(it.readBytes(), Charsets.UTF_8) }, hoSo) })
                },
                maPhien = { "a3-" + UUID.randomUUID().toString().take(8) },
                layKhung = {
                    // MỘT snapshot khung (jpeg + mốc chụp + seq) cho cả ảnh gửi và nhật ký; A4: BangChungKhung.
                    val k = if (_tt.value.dangXem) ChupManHinhService.khungHienTai() else null
                    KhungGui(k?.jpeg, vn.live.assistant.xemanh.BangChungKhung.moTa(k, vn.live.assistant.xemanh.TrangThaiXemAnh.hien,
                        SystemClock.elapsedRealtime()) { jpeg, anh -> vn.live.assistant.xemanh.SoKhungAndroid.moTa(app, jpeg, anh) })
                },
                chayNen = { nen.execute(it) }, chayChinh = chayChinh,
                bao = { gui(it) }, nhatKy = { Log.i(TAG, it) }, dongHo = SystemClock::elapsedRealtime,
                layLuotThu = {
                    val f = java.io.File(app.filesDir, CauHinhGo.TEP)
                    if (f.isFile && f.length() <= CauHinhGo.TOI_DA_BYTE) CauHinhGo.doc(f.readText(Charsets.UTF_8), System.currentTimeMillis())
                    else null
                },
            )
        } catch (e: Exception) {
            Log.w(TAG, "không tạo được nguồn trả lời: ${e.javaClass.simpleName}")
            object : NguonTraLoi {
                override fun hoi(luot: Int, cau: String, giao: vn.live.assistant.giong.GiaoChuTraLoi) =
                    chayChinh { giao.onError("ledger_error") }
                override fun huy(lyDo: String) {}
            }
        }
    }

    private var kho: KhoKey? = null

    /** Kho key trong noBackupFilesDir, mã hoá bằng khoá Android Keystore (android-a3-go-request mục 2). */
    @Synchronized fun khoKey(ctx: Context): KhoKey =
        kho ?: KhoKey(ctx.applicationContext.noBackupFilesDir, KeystoreAesGcm()).also { kho = it }

    /** Đọc lại có key + nhãn (không giải mã). Gọi ở onResume và sau màn key. */
    fun capNhatKey(ctx: Context) {
        val k = khoKey(ctx)
        gui(SuKien.KeyDoi(k.coKey(), k.nhan()))
    }

    fun gui(e: SuKien) {
        dieu?.gui(e) ?: run { _tt.value = _tt.value.ap(e) }
    }

    /** Gọi ở onResume: quyền có thể đổi trong Cài đặt. */
    fun capNhatQuyen(ctx: Context) {
        gui(SuKien.QuyenMic(ctx.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED))
        gui(SuKien.QuyenThongBao(ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED))
        gui(SuKien.QuyenKhungNoi(KhungNoi.coQuyen(ctx)))
        capNhatKey(ctx)
        if (!KhungNoi.coQuyen(ctx)) KhungNoi.an(ctx)
        gui(SuKien.KhungNoi(KhungNoi.dangHien))
    }

    /** checkRecognitionSupport trên máy; đã cài mà chưa thử câu nào là DA_CO_GOI_CHUA_THU (MayGoi), DieuPhien giữ daThu. */
    fun kiemGoi() {
        nhanDang?.kiemHoTro("vi-VN") { h -> dieu?.hoTro(h) ?: gui(SuKien.GoiDoi(MayGoi.tuHoTro(h))) }
    }

    /** Nút Thử lại ở ô Nghe: kiểm lại gói và mở lại PhienNghe nếu nó dừng vì lỗi. */
    fun thuLaiNghe() {
        kiemGoi()
        dieu?.thuLaiNghe()
    }

    fun taiGoi() {
        nhanDang?.taiGoi("vi-VN") { e ->
            gui(SuKien.GoiDoi(MayGoi.khiTai(_tt.value.goi, e)))
            if (e == SuKienTai.Xong) kiemGoi()   // không báo sẵn sàng từ callback tải xong (android-ui-copy mục 3)
        }
    }
}
