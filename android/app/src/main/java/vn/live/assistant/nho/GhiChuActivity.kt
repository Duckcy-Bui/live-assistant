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
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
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

private data class KhoMan(val controller: QuanLyGhiChu, val master: Boolean, val profiles: List<HoSoHienThi>)

@Composable
private fun ManNho(activity: GhiChuActivity) {
    val scope = rememberCoroutineScope()
    var model by remember { mutableStateOf<KhoMan?>(null) }
    var profile by remember { mutableStateOf("chung") }
    var listing by remember { mutableStateOf<NoteListing?>(null) }
    var selected by remember { mutableStateOf<NoteRead?>(null) }
    var edit by remember { mutableStateOf(false) }
    var draft by remember { mutableStateOf<NoteContent?>(null) }
    var token by remember { mutableStateOf<QuanLyGhiChu.XacNhan?>(null) }
    var all by remember { mutableStateOf(false) }
    var step by remember { mutableStateOf(0) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }
    fun chay(action: suspend () -> Unit) {
        if (busy) return
        busy = true
        scope.launch {
            try { action() }
            catch (e: CancellationException) { throw e }
            catch (e: NoteError) { message = CauNho.loi(e.code) }
            catch (_: Exception) { message = CauNho.LOI }
            finally { busy = false }
        }
    }
    fun boChon() { selected = null; draft = null; edit = false; token = null; step = 0; model?.controller?.huyXoa() }
    suspend fun tai(p: String) {
        val rows = withContext(Dispatchers.IO) { model!!.controller.danhSach(p) }
        listing = rows
    }
    LaunchedEffect(Unit) {
        chay {
            val loaded = withContext(Dispatchers.IO) {
                val files = activity.filesDir.toPath()
                val flag = CoNho.docTep(files)
                val profiles = activity.assets.open("settings/profiles.json").bufferedReader(Charsets.UTF_8).use {
                    DanhSachHoSo.doc(it.readText()).muc
                }
                KhoMan(QuanLyGhiChu(MemoryNoteStore.forApp(activity, flag), flag,
                    { CoNho.docTep(files) }, { SystemClock.elapsedRealtime() }), flag, profiles)
            }
            model = loaded; tai(profile)
        }
    }
    DisposableEffect(model) { onDispose { model?.controller?.huyXoa() } }
    val m = model
    val ten = m?.profiles?.firstOrNull { it.id == profile }?.ten ?: profile
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(CauNho.TIEU_DE, style = MaterialTheme.typography.headlineSmall)
        Text(CauNho.HAN)
        if (m != null) {
            if (!m.master) Text(CauNho.CHUA_MO)
            for (p in m.profiles) OutlinedButton(enabled = !busy && p.id != profile, onClick = {
                boChon(); listing = null; profile = p.id; message = null
                chay { tai(p.id) }
            }) { Text(p.ten) }
            Text(ten, style = MaterialTheme.typography.titleLarge)
            listing?.let { rows ->
                Row {
                    Text(CauNho.bat(ten), Modifier.weight(1f))
                    Switch(checked = rows.state.enabled, enabled = !busy && (m.master || rows.state.enabled), onCheckedChange = { value ->
                        boChon(); message = null
                        chay {
                            withContext(Dispatchers.IO) { m.controller.batHoSo(profile, value, rows.state.epoch) }
                            if (!value) message = CauNho.tat(ten)
                            tai(profile)
                        }
                    })
                }
                if (selected == null) {
                    if (rows.notes.isEmpty()) Text(CauNho.RONG)
                    for (n in rows.notes) OutlinedButton(enabled = !busy, onClick = {
                        chay {
                            val read = withContext(Dispatchers.IO) { m.controller.xem(profile, n.id) }
                            selected = read; draft = read.note.content; edit = false; message = null
                        }
                    }, modifier = Modifier.fillMaxWidth()) {
                        Column { Text(n.content.title); Text(han(n.expiresAt)) }
                    }
                    OutlinedButton(enabled = !busy && rows.notes.isNotEmpty(), onClick = {
                        all = true; token = m.controller.batDauXoa(profile, rows); step = 1
                    }) { Text(CauNho.XOA_HET) }
                } else selected?.let { read ->
                    Text(han(read.note.expiresAt))
                    if (edit) {
                        Text(CauNho.NHAP)
                        SuaGhiChu(draft!!, !busy) { draft = it }
                        Button(enabled = !busy, onClick = {
                            chay {
                                withContext(Dispatchers.IO) { m.controller.luu(read, BanSuaGhiChu.noiDung(draft!!)) }
                                boChon(); message = CauNho.daLuu(ten); tai(profile)
                            }
                        }) { Text(CauNho.LUU) }
                    } else {
                        XemGhiChu(read.note.content)
                        if (!m.master || !read.state.enabled) Text(CauNho.SUA_TAT)
                        Button(enabled = !busy && m.master && read.state.enabled, onClick = { draft = BanSuaGhiChu.mo(read.note.content); edit = true }) { Text(CauNho.SUA) }
                    }
                    OutlinedButton(enabled = !busy, onClick = {
                        // get() có thể đã dọn hạn/tăng epoch: dùng đúng snapshot của bản chi tiết vừa đọc.
                        val snapshot = NoteListing(read.state, listOf(read.note), read.clockRollback)
                        all = false; token = m.controller.batDauXoa(profile, snapshot, read.note.id); step = 1
                    }) { Text(CauNho.XOA) }
                    OutlinedButton(enabled = !busy, onClick = { boChon(); chay { tai(profile) } }) { Text(CauCaiDat.HUY) }
                }
            }
            OutlinedButton(enabled = !busy, onClick = { boChon(); message = null; chay { tai(profile) } }) { Text("Mở lại danh sách") }
        }
        message?.let { Text(it) }
        if (busy) CircularProgressIndicator()
        OutlinedButton(onClick = { activity.finish() }) { Text(CauCaiDat.DONG) }
    }
    if (step > 0 && token != null) AlertDialog(
        properties = DialogProperties(securePolicy = SecureFlagPolicy.SecureOn),
        onDismissRequest = { m?.controller?.huyXoa(); token = null; step = 0 },
        title = { Text(if (step == 1) CauNho.XOA else CauNho.XAC_NHAN) },
        text = { Text(CauNho.xoa(ten, if (all) listing?.notes?.size ?: 0 else null)) },
        confirmButton = { TextButton(enabled = !busy, onClick = {
            if (step == 1) {
                try { token = m!!.controller.buocHai(token!!); step = 2 }
                catch (e: NoteError) { message = CauNho.loi(e.code); step = 0; token = null }
            } else {
                val confirmed = token!!; step = 0; token = null
                chay {
                    try {
                        withContext(Dispatchers.IO) { m!!.controller.xoa(confirmed) }
                        boChon(); message = CauNho.DA_XOA; tai(profile)
                    } catch (e: NoteError) {
                        boChon(); message = if (e.code == "stale_epoch") CauNho.DA_DOI else CauNho.CHUA_XOA
                    }
                }
            }
        }) { Text(CauNho.XAC_NHAN) } },
        dismissButton = { TextButton(onClick = { m?.controller?.huyXoa(); token = null; step = 0 }) { Text(CauCaiDat.HUY) } },
    )
}

private fun han(seconds: Long): String = CauNho.hetHan(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm")
    .withZone(ZoneId.systemDefault()).format(Instant.ofEpochSecond(seconds)))
private fun nguon(source: String) = when (source) {
    "assistant_said" -> "Trợ lý đã nói"
    "user_confirmed" -> "Người dùng đã xác nhận"
    else -> "Người dùng đã kể"
}
@Composable private fun XemGhiChu(c: NoteContent) {
    val fields = listOf(c.title, c.goal, c.done.joinToString("\n") { "${nguon(it.source)}: ${it.text}" },
        c.pending.joinToString("\n"), c.nextStep, c.uncertain.joinToString("\n"))
    fields.forEachIndexed { i, value -> Text("${CauNho.nhan[i]}: $value") }
}
@Composable private fun SuaGhiChu(c: NoteContent, enabled: Boolean, change: (NoteContent) -> Unit) {
    OutlinedTextField(c.title, { change(c.copy(title = it)) }, label = { Text(CauNho.nhan[0]) }, enabled = enabled)
    OutlinedTextField(c.goal, { change(c.copy(goal = it)) }, label = { Text(CauNho.nhan[1]) }, enabled = enabled)
    // Giữ nguồn từng mục đã lưu, không đổi lời trợ lý thành việc người dùng đã làm.
    for (i in c.done.indices) OutlinedTextField(c.done[i].text, { text ->
        change(c.copy(done = c.done.mapIndexed { j, d -> if (i == j) d.copy(text = text) else d }))
    }, label = { Text("${CauNho.nhan[2]} ${i + 1} (${nguon(c.done[i].source)})") }, enabled = enabled)
    for (i in c.pending.indices) OutlinedTextField(c.pending[i], { text ->
        change(c.copy(pending = c.pending.mapIndexed { j, s -> if (i == j) text else s }))
    }, label = { Text("${CauNho.nhan[3]} ${i + 1}") }, enabled = enabled)
    OutlinedTextField(c.nextStep, { change(c.copy(nextStep = it)) }, label = { Text(CauNho.nhan[4]) }, enabled = enabled)
    for (i in c.uncertain.indices) OutlinedTextField(c.uncertain[i], { text ->
        change(c.copy(uncertain = c.uncertain.mapIndexed { j, s -> if (i == j) text else s }))
    }, label = { Text("${CauNho.nhan[5]} ${i + 1}") }, enabled = enabled)
}
