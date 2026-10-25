package vn.live.assistant.caidat

import android.os.Bundle
import android.content.Intent
import vn.live.assistant.nho.GhiChuActivity
import vn.live.assistant.nho.CauNho
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.isTraversalGroup
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import vn.live.assistant.bimat.CauKey
import vn.live.assistant.bimat.NutXoaKeyHaiBuoc
import vn.live.assistant.brain.BudgetLedger
import vn.live.assistant.phien.PhienChung
import java.text.NumberFormat
import java.util.Locale

/** Chỉ UI + một ID mặc định trong prefs; không khởi tạo engine/model/micro hoặc đổi runtime phiên. */
class CaiDatActivity : ComponentActivity() {
    private var promptHoSoBat by mutableStateOf(false)
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val danhSach = runCatching {
            assets.open("settings/profiles.json").bufferedReader(Charsets.UTF_8).use { DanhSachHoSo.doc(it.readText()) }
        }.getOrNull()
        val chon = danhSach?.let { ChonHoSoMacDinh(it, KhoCaiDatAndroid(this)) }
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(background = Color(0xFF101214), surface = Color(0xFF15181B))) {
                val tt by PhienChung.trangThai.collectAsState()
                var luu by remember { mutableStateOf(chon?.doc()) }
                var dangChon by remember { mutableStateOf(luu?.dangChon?.id) }
                var veMacDinh by remember { mutableStateOf(false) }
                var bao by remember { mutableStateOf<String?>(null) }
                LaunchedEffect(promptHoSoBat) { bao = null } // Không giữ lời xác nhận của biến thể cờ cũ.
                val so = remember { NumberFormat.getIntegerInstance(Locale.forLanguageTag("vi-VN")) }
                CompositionLocalProvider(LocalContentColor provides MaterialTheme.colorScheme.onBackground) {
                    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)
                        .safeDrawingPadding().imePadding().semantics { isTraversalGroup = true }.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text(CauCaiDat.TIEU_DE, fontSize = 22.sp, color = MaterialTheme.colorScheme.onBackground, modifier = Modifier.semantics { heading() })
                        Text(CauCaiDat.HO_SO, fontSize = 18.sp, modifier = Modifier.semantics { heading() })
                        Text(CauCaiDat.giaiThichHoSo(promptHoSoBat))
                        danhSach?.lay(danhSach.macDinh)?.let { Text(CauCaiDat.macDinh(it.ten)) }
                        luu?.daLuu?.let { Text(CauCaiDat.daLuu(it.ten)) }
                        when (luu?.loi) {
                            LoiDocCaiDat.KHONG_DOC_DUOC -> { Text(CauCaiDat.LOI_DOC); Text(CauCaiDat.DANG_HIEN_MAC_DINH) }
                            LoiDocCaiDat.HO_SO_KHONG_CON -> Text(CauCaiDat.HO_SO_KHONG_CON)
                            null -> {}
                        }
                        if (danhSach == null) Text(CauCaiDat.LOI_DOC) else {
                            Text(CauCaiDat.CHON_HO_SO)
                            Column(Modifier.selectableGroup()) {
                            for (hoSo in danhSach.muc) Row(
                                Modifier.fillMaxWidth().heightIn(min = 48.dp).selectable(selected = dangChon == hoSo.id, role = Role.RadioButton,
                                    onClick = { dangChon = hoSo.id; veMacDinh = false; bao = null }).padding(vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                RadioButton(selected = dangChon == hoSo.id, onClick = null, modifier = Modifier.clearAndSetSemantics {})
                                Column(Modifier.weight(1f).padding(start = 8.dp)) {
                                    Text(hoSo.ten)
                                    CauCaiDat.moTa(hoSo.id)?.let { Text(it, fontSize = 14.sp) }
                                }
                            }
                            }
                            Button(onClick = {
                                val hoSo = danhSach.lay(dangChon)
                                if (hoSo == null) bao = CauCaiDat.LOI_LUU
                                else if (hoSo.id == luu?.daLuu?.id) bao = CauCaiDat.KHONG_DOI
                                else if (chon!!.ghi(hoSo.id)) {
                                    luu = CaiDatDaDoc(hoSo, hoSo)
                                    bao = if (veMacDinh) CauCaiDat.daLuuMacDinh(hoSo, promptHoSoBat) else CauCaiDat.daLuuHoSo(hoSo, promptHoSoBat)
                                    veMacDinh = false
                                } else bao = CauCaiDat.LOI_LUU
                            }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(CauCaiDat.LUU) }
                            OutlinedButton(onClick = {
                                dangChon = danhSach.macDinh; veMacDinh = true; bao = CauCaiDat.CHON_MAC_DINH
                            }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(CauCaiDat.VE_MAC_DINH) }
                        }
                        bao?.let { Text(it, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }) }
                        HorizontalDivider()
                        OutlinedButton(onClick = { startActivity(Intent(this@CaiDatActivity, GhiChuActivity::class.java)) },
                            modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(CauNho.MO) }
                        Text(CauCaiDat.GIOI_HAN, fontSize = 18.sp, modifier = Modifier.semantics { heading() })
                        Text("${CauCaiDat.TRAN_NGAY}: ${so.format(BudgetLedger.DAY_CAP)}đ")
                        Text("${CauCaiDat.TRAN_GIO}: ${so.format(BudgetLedger.HOUR_CAP)}đ")
                        Text(CauCaiDat.GIAI_THICH_TRAN)
                        HorizontalDivider()
                        Text(CauCaiDat.GIONG, fontSize = 18.sp, modifier = Modifier.semantics { heading() })
                        Text(CauCaiDat.GIU_GIONG)
                        when (tt.giong) {
                            true -> Text(CauCaiDat.GIONG_TREN_MAY)
                            false -> Text(CauCaiDat.GIONG_CHUA_SAN_SANG)
                            null -> {}
                        }
                        HorizontalDivider()
                        Text(CauKey.O_DICH_VU, fontSize = 18.sp, modifier = Modifier.semantics { heading() })
                        Text(if (tt.coKey) CauKey.daCo(tt.nhanKey) else CauKey.CHUA_CO)
                        NutXoaKeyHaiBuoc(PhienChung.khoKey(this@CaiDatActivity), tt, { PhienChung.trangThai.value }) {
                            PhienChung.capNhatKey(this@CaiDatActivity)
                        }
                        OutlinedButton(onClick = { finish() }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                            Text(CauCaiDat.DONG)
                        }
                    }
                }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        promptHoSoBat = CoPromptHoSo.docTep(filesDir.toPath())
        PhienChung.capNhatKey(this) // Chỉ metadata; đúng cả khi Android khôi phục riêng màn Cài đặt.
    }
}
