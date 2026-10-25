package vn.live.assistant.nho

import android.os.Bundle
import android.os.SystemClock
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.isTraversalGroup
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties
import androidx.compose.ui.window.SecureFlagPolicy
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import vn.live.assistant.brain.memory.*
import vn.live.assistant.caidat.CauCaiDat
import vn.live.assistant.caidat.DanhSachHoSo
import vn.live.assistant.caidat.HoSoHienThi
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

/** Toàn bộ note/nháp/dialog chỉ ở cửa sổ riêng được bảo vệ; không Intent content/saved state/log.
 * FLAG_SECURE + tắt screenshot recents + lớp đen native trước onPause. Chưa là bằng chứng A06. */
class GhiChuActivity : ComponentActivity() {
    private var active by mutableStateOf(false)
    private var generation by mutableStateOf(0)
    private var cover: View? = null
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        setRecentsScreenshotEnabled(false)
        window.decorView.importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
        setContent {
            MaterialTheme(colorScheme = darkColorScheme()) {
                Surface(Modifier.fillMaxSize()) {
                    key(generation) {
                        if (active) ManNho(this@GhiChuActivity) else Box(Modifier.fillMaxSize().background(Color.Black))
                    }
                    if (active) SideEffect { cover?.let { (it.parent as? ViewGroup)?.removeView(it) }; cover = null }
                }
            }
        }
    }
    override fun onResume() { super.onResume(); generation++; active = true }
    override fun onPause() {
        cover = View(this).apply { setBackgroundColor(android.graphics.Color.BLACK) }.also {
            (window.decorView as ViewGroup).addView(it, ViewGroup.LayoutParams(-1, -1))
        }
        active = false // bỏ nháp/token khi rời app; không rememberSaveable hoặc saved-instance content.
        super.onPause()
    }
}

private data class KhoMan(val controller: QuanLyGhiChu, val tao: TaoGhiChu, val master: Boolean, val profiles: List<HoSoHienThi>)

@Composable
private fun ManNho(activity: GhiChuActivity) {
    val scope = rememberCoroutineScope()
    var model by remember { mutableStateOf<KhoMan?>(null) }
    var profile by remember { mutableStateOf("chung") }
    var docDanhSach by remember { mutableStateOf(DocDanhSachGhiChu()) }
    val listing = docDanhSach.ketQua
    var selected by remember { mutableStateOf<NoteRead?>(null) }
    var edit by remember { mutableStateOf(false) }
    var taoHopLe by remember { mutableStateOf(false) }
    var dangKiemTao by remember { mutableStateOf(false) }
    var banMoi by remember { mutableStateOf<TaoGhiChu.BanMoi?>(null) }
    var xacNhanLuu by remember { mutableStateOf<TaoGhiChu.XacNhan?>(null) }
    var draft by remember { mutableStateOf<NoteContent?>(null) }
    var xoa by remember { mutableStateOf<XacNhanXoaGhiChu?>(null) }
    var masterNow by remember { mutableStateOf(false) }
    var operation by remember { mutableStateOf(CauNho.DANG_DOC) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }
    fun chay(baoDangLam: String = CauNho.DANG_DOC, action: suspend () -> Unit) {
        if (busy) return
        val tao = dangKiemTao || baoDangLam == CauTaoGhiChu.DANG_LUU
        busy = true; operation = baoDangLam; message = null
        scope.launch {
            try { action() }
            catch (e: CancellationException) { throw e }
            catch (e: NoteError) {
                if (baoDangLam == CauNho.DANG_DOC && (!tao || banMoi == null)) docDanhSach = docDanhSach.loi()
                if (e.code == "master_disabled") {
                    masterNow = false; edit = false
                    if (banMoi == null) draft = null
                }
                if (tao && !TaoGhiChu.loiNoiDung(e.code)) taoHopLe = false
                val tenLoi = model?.profiles?.firstOrNull { it.id == profile }?.ten ?: profile
                message = if (tao) CauTaoGhiChu.loi(e.code, tenLoi, baoDangLam == CauTaoGhiChu.DANG_LUU) else CauNho.loi(e.code, model?.profiles?.firstOrNull { it.id == profile }?.ten ?: profile,
                    baoDangLam == CauNho.DANG_LUU)
            }
            catch (_: Exception) {
                if (baoDangLam == CauNho.DANG_DOC && (!tao || banMoi == null)) docDanhSach = docDanhSach.loi()
                if (tao) taoHopLe = false
                message = if (tao) {
                    if (baoDangLam == CauTaoGhiChu.DANG_LUU) CauTaoGhiChu.LOI_LUU else CauTaoGhiChu.CHUA_KIEM
                } else if (baoDangLam == CauNho.DANG_LUU) CauNho.LOI_LUU else CauNho.LOI_DOC
            }
            finally { busy = false; dangKiemTao = false }
        }
    }
    fun boChon() { selected = null; draft = null; edit = false; xoa = null; model?.controller?.huyXoa(); model?.tao?.huy(); banMoi = null; xacNhanLuu = null; taoHopLe = false }
    fun moXoa(snapshot: NoteListing, id: String? = null) {
        if (busy) return
        val controller = model?.controller ?: return
        message = null
        try { xoa = XacNhanXoaGhiChu.mo(controller, profile, snapshot, id) }
        catch (e: NoteError) {
            controller.huyXoa(); xoa = null
            message = CauNho.loi(e.code, model?.profiles?.firstOrNull { it.id == profile }?.ten ?: profile)
        } catch (_: Exception) { controller.huyXoa(); xoa = null; message = CauNho.LOI_DOC }
    }
    suspend fun tai(p: String) {
        val yeuCau = docDanhSach.batDau(p)
        docDanhSach = yeuCau // Bỏ kết quả cũ TRƯỚC khi chờ I/O.
        try {
            val rows = withContext(Dispatchers.IO) { model!!.controller.danhSach(p) }
            docDanhSach = docDanhSach.thanhCong(yeuCau, rows)
        } catch (e: Exception) {
            docDanhSach = docDanhSach.thatBai(yeuCau)
            throw e
        }
    }
    LaunchedEffect(Unit) {
        chay {
            val loaded = withContext(Dispatchers.IO) {
                val files = activity.filesDir.toPath()
                val flag = CoNho.docTep(files)
                val profiles = activity.assets.open("settings/profiles.json").bufferedReader(Charsets.UTF_8).use {
                    DanhSachHoSo.doc(it.readText()).muc
                }
                val store = MemoryNoteStore.forApp(activity, flag)
                KhoMan(QuanLyGhiChu(store, flag, { CoNho.docTep(files) }, { SystemClock.elapsedRealtime() }),
                    TaoGhiChu(store, flag, { CoNho.docTep(files) }, { SystemClock.elapsedRealtime() }), flag, profiles)
            }
            model = loaded; masterNow = loaded.master; tai(profile)
        }
    }
    DisposableEffect(model) { onDispose { model?.controller?.huyXoa(); model?.tao?.huy() } }
    val m = model
    val ten = m?.profiles?.firstOrNull { it.id == profile }?.ten ?: profile
    Column(Modifier.fillMaxSize().safeDrawingPadding().imePadding().semantics { isTraversalGroup = true }.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(CauNho.TIEU_DE, style = MaterialTheme.typography.headlineSmall, modifier = Modifier.semantics { heading() })
        Text(CauNho.PHAM_VI)
        Text(CauNho.HAN)
        if (m != null) {
            if (!masterNow) Text(CauNho.CHUA_MO)
            for (p in m.profiles) OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy && p.id != profile, onClick = {
                boChon(); docDanhSach = docDanhSach.batDau(p.id); profile = p.id; message = null
                chay { tai(p.id) }
            }) { Text(p.ten) }
            Text(CauNho.hoSo(ten), style = MaterialTheme.typography.titleLarge, modifier = Modifier.semantics { heading() })
            listing?.let { rows ->
                Row(Modifier.fillMaxWidth().heightIn(min = 48.dp).toggleable(
                    value = rows.state.enabled, enabled = !busy && (masterNow || rows.state.enabled), role = Role.Switch,
                    onValueChange = { value ->
                        boChon(); message = null
                        chay {
                            withContext(Dispatchers.IO) { m.controller.batHoSo(profile, value, rows.state.epoch) }
                            if (!value) message = CauNho.tat(ten)
                            tai(profile)
                        }
                    }), verticalAlignment = Alignment.CenterVertically) {
                    Text(CauNho.bat(ten), Modifier.weight(1f))
                    Switch(checked = rows.state.enabled, enabled = !busy && (masterNow || rows.state.enabled),
                        onCheckedChange = null, modifier = Modifier.clearAndSetSemantics {})
                }
                if (banMoi != null) {
                    Text(CauTaoGhiChu.TIEU_DE, modifier = Modifier.semantics { heading() })
                    Text(CauTaoGhiChu.NHAP)
                    Text(CauTaoGhiChu.PHAM_VI)
                    Text("${CauNho.NGUON}: ${CauTaoGhiChu.TU_GHI}")
                    SuaGhiChu(draft!!, !busy, tuGhi = true) { draft = it }
                    Button(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy && taoHopLe && masterNow && rows.state.enabled, onClick = {
                        val ban = banMoi ?: return@Button
                        val content = draft ?: return@Button
                        dangKiemTao = true
                        chay {
                            xacNhanLuu = withContext(Dispatchers.IO) { m.tao.xacNhan(ban, BanSuaGhiChu.noiDung(content)) }
                        }
                    }) { Text(CauTaoGhiChu.LUU) }
                    OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = { boChon(); chay { tai(profile) } }) { Text(CauCaiDat.HUY) }
                } else if (selected == null) {
                    if (!masterNow) Text(CauTaoGhiChu.MASTER_TAT)
                    else if (!rows.state.enabled) Text(CauTaoGhiChu.hoSoTat(ten))
                    if (rows.tongSoGhiChu >= MAX_NOTES) Text(CauTaoGhiChu.day(ten))
                    Button(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy && masterNow && rows.state.enabled && rows.tongSoGhiChu < MAX_NOTES, onClick = {
                        boChon(); dangKiemTao = true
                        chay {
                            banMoi = withContext(Dispatchers.IO) { m.tao.mo(profile) }
                            draft = BanSuaGhiChu.mo(NoteContent("", "", emptyList(), emptyList(), "", emptyList())); taoHopLe = true
                        }
                    }) { Text(CauTaoGhiChu.TAO) }
                    if (!busy && docDanhSach.hienRong) Text(CauNho.RONG)
                    for (n in rows.notes) OutlinedButton(enabled = !busy, onClick = {
                        chay {
                            val read = withContext(Dispatchers.IO) { m.controller.xem(profile, n.id) }
                            selected = read; draft = read.note.content; edit = false; message = null
                        }
                    }, modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp)) {
                        Column { Text(n.content.title); Text(han(n.expiresAt)) }
                    }
                    for ((index, n) in rows.mucKhongHienThi.withIndex()) key(n.id) {
                        GhiChuKhongHienThi(index + 1, rows.mucKhongHienThi.size > 1, !busy) {
                            moXoa(rows, n.id)
                        }
                    }
                    OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy && rows.tongSoGhiChu > 0, onClick = {
                        moXoa(rows)
                    }) { Text(CauNho.XOA_HET) }
                } else selected?.let { read ->
                    Text(han(read.note.expiresAt))
                    if (edit) {
                        Text(CauNho.NHAP)
                        SuaGhiChu(draft!!, !busy, tuGhi = read.note.scope.kind == "manual") { draft = it }
                        Button(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = {
                            chay(CauNho.DANG_LUU) {
                                withContext(Dispatchers.IO) { m.controller.luu(read, BanSuaGhiChu.noiDung(draft!!)) }
                                boChon(); message = CauNho.daLuu(ten); tai(profile)
                            }
                        }) { Text(CauNho.LUU) }
                    } else {
                        XemGhiChu(read.note.content, read.note.scope.kind == "manual")
                        if (masterNow && !read.state.enabled) Text(CauNho.khoaHoSo(ten))
                        Button(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy && masterNow && read.state.enabled, onClick = { draft = BanSuaGhiChu.mo(read.note.content); edit = true }) { Text(CauNho.SUA) }
                    }
                    OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = {
                        // get() có thể đã dọn hạn/tăng epoch: dùng đúng snapshot của bản chi tiết vừa đọc.
                        val snapshot = NoteListing(read.state, listOf(read.note), read.clockRollback)
                        moXoa(snapshot, read.note.id)
                    }) { Text(CauNho.XOA) }
                    OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = { boChon(); chay { tai(profile) } }) { Text(if (edit) CauCaiDat.HUY else CauNho.QUAY_LAI) }
                }
            }
            OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = { boChon(); message = null; chay { tai(profile) } }) { Text(CauNho.THU_LAI) }
        }
        message?.let { Text(it, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }) }
        if (busy) { Text(operation, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }); CircularProgressIndicator(modifier = Modifier.clearAndSetSemantics {}) }
        OutlinedButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = { activity.finish() }) { Text(CauCaiDat.DONG) }
    }
    if (xacNhanLuu != null) AlertDialog(
        properties = DialogProperties(securePolicy = SecureFlagPolicy.SecureOn),
        onDismissRequest = { m?.tao?.huyXacNhan(); xacNhanLuu = null },
        title = { Text(CauTaoGhiChu.TIEU_DE_XAC_NHAN) },
        text = { Text(CauTaoGhiChu.noiDung(ten), modifier = Modifier.verticalScroll(rememberScrollState())) },
        confirmButton = { TextButton(modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = {
            if (busy) return@TextButton
            val confirmed = xacNhanLuu ?: return@TextButton
            xacNhanLuu = null
            chay(CauTaoGhiChu.DANG_LUU) {
                try {
                    withContext(Dispatchers.IO) { m!!.tao.luu(confirmed) }
                    boChon(); message = CauTaoGhiChu.daLuu(ten); tai(profile)
                } catch (e: NoteError) {
                    if (!TaoGhiChu.loiNoiDung(e.code)) taoHopLe = false // Giữ nháp, yêu cầu kiểm lại danh sách; không retry tự động.
                    throw e
                }
            }
        }) { Text(CauTaoGhiChu.XAC_NHAN) } },
        dismissButton = { TextButton(modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = { m?.tao?.huyXacNhan(); xacNhanLuu = null }) { Text(CauCaiDat.HUY) } },
    )
    val dialogXoa = xoa
    if (dialogXoa != null) AlertDialog(
        properties = DialogProperties(securePolicy = SecureFlagPolicy.SecureOn),
        onDismissRequest = { m?.controller?.huyXoa(); xoa = null },
        title = { Text(CauNho.tieuDeXoa(dialogXoa.tatCa)) },
        text = { Column(Modifier.verticalScroll(rememberScrollState())) { Text(dialogXoa.noiDung(ten)); Text(CauNho.PHAM_VI_XOA) } },
        confirmButton = { TextButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), enabled = !busy, onClick = {
            if (busy || xoa !== dialogXoa) return@TextButton
            val confirmed = dialogXoa; xoa = null
            chay(CauNho.DANG_XOA) {
                try {
                    withContext(Dispatchers.IO) { m!!.controller.xoa(confirmed.token) }
                    boChon(); message = if (confirmed.tatCa) CauNho.daXoaHet(ten) else CauNho.DA_XOA; tai(profile)
                } catch (e: NoteError) {
                    boChon(); message = when(e.code) {
                        "stale_epoch", "stale_revision", "file_changed" -> CauNho.DA_DOI
                        "confirmation_required" -> CauNho.HET_XAC_NHAN
                        else -> CauNho.CHUA_XOA
                    }
                } catch (_: Exception) { boChon(); message = CauNho.CHUA_XOA }
            }
        }) { Text(CauNho.XAC_NHAN) } },
        dismissButton = { TextButton(modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = { m?.controller?.huyXoa(); xoa = null }) { Text(CauCaiDat.HUY) } },
    )
}

/** Chỉ nhãn chung theo PO và hành động xoá; không nhận MemoryNote hay đọc nội dung bị chặn. */
@Composable
private fun GhiChuKhongHienThi(soThuTu: Int, nhieu: Boolean, enabled: Boolean, xoa: () -> Unit) {
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(CauNho.khongHienThi(soThuTu, nhieu))
        Text(CauNho.GIAI_THICH_KHONG_HIEN_THI)
        OutlinedButton(onClick = xoa, enabled = enabled,
            modifier = Modifier.fillMaxWidth().sizeIn(minWidth = 48.dp, minHeight = 48.dp)) { Text(CauNho.XOA) }
    }
}

private fun han(seconds: Long): String = CauNho.hetHan(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")
    .withZone(ZoneId.systemDefault()).format(Instant.ofEpochSecond(seconds)))
@Composable private fun XemGhiChu(c: NoteContent, tuGhi: Boolean) {
    if (tuGhi) Text("${CauNho.NGUON}: ${CauTaoGhiChu.TU_GHI}")
    val fields = listOf(c.title, c.goal, c.done.joinToString("\n") { "${CauNho.NGUON}: ${nguonMuc(it.source, tuGhi)}: ${it.text}" },
        c.pending.joinToString("\n"), c.nextStep, c.uncertain.joinToString("\n"))
    fields.forEachIndexed { i, value -> Text("${CauNho.nhan[i]}: ${value.ifBlank { CauNho.CHUA_GHI }}") }
}
@Composable private fun SuaGhiChu(c: NoteContent, enabled: Boolean, tuGhi: Boolean = false, change: (NoteContent) -> Unit) {
    OutlinedTextField(c.title, { change(c.copy(title = it)) }, label = { Text(CauNho.nhan[0]) }, enabled = enabled, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp))
    OutlinedTextField(c.goal, { change(c.copy(goal = it)) }, label = { Text(CauNho.nhan[1]) }, enabled = enabled, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp))
    // Giữ nguồn từng mục đã lưu, không đổi lời trợ lý thành việc người dùng đã làm.
    for (i in c.done.indices) OutlinedTextField(c.done[i].text, { text ->
        change(c.copy(done = c.done.mapIndexed { j, d -> if (i == j) d.copy(text = text) else d }))
    }, label = { Text("${CauNho.nhan[2]} ${i + 1} (${CauNho.NGUON}: ${nguonMuc(c.done[i].source, tuGhi)})") }, enabled = enabled, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp))
    for (i in c.pending.indices) OutlinedTextField(c.pending[i], { text ->
        change(c.copy(pending = c.pending.mapIndexed { j, s -> if (i == j) text else s }))
    }, label = { Text("${CauNho.nhan[3]} ${i + 1}") }, enabled = enabled, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp))
    OutlinedTextField(c.nextStep, { change(c.copy(nextStep = it)) }, label = { Text(CauNho.nhan[4]) }, enabled = enabled, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp))
    for (i in c.uncertain.indices) OutlinedTextField(c.uncertain[i], { text ->
        change(c.copy(uncertain = c.uncertain.mapIndexed { j, s -> if (i == j) text else s }))
    }, label = { Text("${CauNho.nhan[5]} ${i + 1}") }, enabled = enabled, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp))
}

private fun nguonMuc(source: String, tuGhi: Boolean) = if (tuGhi && source == "user_reported") CauTaoGhiChu.TU_GHI else CauNho.nguon(source)
