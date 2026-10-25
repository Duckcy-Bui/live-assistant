package vn.live.assistant

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.media.projection.MediaProjectionConfig
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.isTraversalGroup
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import vn.live.assistant.trogiup.MauTroNang
import vn.live.assistant.chup.ChupManHinhService
import vn.live.assistant.chup.KhungNoi
import vn.live.assistant.chup.TrangThai
import vn.live.assistant.chup.dongSoDo
import vn.live.assistant.giong.CauGoi
import vn.live.assistant.bimat.CauKey
import vn.live.assistant.bimat.KeyActivity
import vn.live.assistant.giong.MayGoi
import vn.live.assistant.caidat.CaiDatActivity
import vn.live.assistant.caidat.CauCaiDat
import vn.live.assistant.phien.CauPhien
import vn.live.assistant.phien.ChiaSe
import vn.live.assistant.phien.Nghe
import vn.live.assistant.phien.Phien
import vn.live.assistant.phien.PhienChung
import vn.live.assistant.phien.SuKien
import vn.live.assistant.phien.TrangThaiPhien

// A3 (L-58): màn phiên chính. Token màu L-53 của bản máy tính, bản rút gọn một cột cho 720×1600 (360 dp).
private val Nen = Color(MauTroNang.NEN)
private val Khoi = Color(MauTroNang.KHOI)
private val O = Color(MauTroNang.O)
private val Vien = Color(0xFF2A2F35)
private val Chu = Color(MauTroNang.CHU)
private val Phu = Color(MauTroNang.PHU)
private val Nhan = Color(MauTroNang.NHAN)
private val NgheMau = Color(MauTroNang.NGHE)
private val Noi = Color(0xFFF0B65A)
private val NoiChu = Color(MauTroNang.NOI_CHU)
private val NoiNen = Color(MauTroNang.NOI_NEN)
private val Chen = Color(0xFFE8894A)
private val ChenChu = Color(MauTroNang.CHEN_CHU)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        PhienChung.khoiTao(this)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(background = Nen, surface = Khoi, primary = NgheMau, onSurface = Chu)) {
                ManHinhPhien()
            }
        }
    }

    override fun onResume() {
        super.onResume()
        PhienChung.capNhatQuyen(this)
    }
}

private fun moCaiDatKhungNoi(ctx: Context) =
    ctx.startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:${ctx.packageName}")))

@Composable
fun ManHinhPhien() {
    val ctx = LocalContext.current
    val s by PhienChung.trangThai.collectAsState()
    val soDo by TrangThai.soDo.collectAsState()
    var hoi by remember { mutableStateOf<CauPhien.GiaiThich?>(null) }

    val xinMic = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { PhienChung.gui(SuKien.QuyenMic(it)) }
    // Hộp hệ thống: người dùng tự chọn một app hay cả màn hình (Android 14+, createConfigForUserChoice)
    val xinChup = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { kq ->
        if (kq.resultCode == Activity.RESULT_OK && kq.data != null) ChupManHinhService.batDau(ctx, kq.resultCode, kq.data!!)
        else PhienChung.gui(SuKien.ChiaSeHuy)
    }
    val moChup = {
        val mpm = ctx.getSystemService(MediaProjectionManager::class.java)
        xinChup.launch(mpm.createScreenCaptureIntent(MediaProjectionConfig.createConfigForUserChoice()))
    }
    val xinThongBao = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        PhienChung.gui(SuKien.QuyenThongBao(it)); moChup()
    }

    hoi?.let { g ->
        val dong = { hoi = null }
        AlertDialog(
            onDismissRequest = dong,
            containerColor = Khoi,
            title = { Text(g.tieuDe, color = Chu) },
            text = { Text(g.noiDung, color = Phu, fontSize = 15.sp, modifier = Modifier.verticalScroll(rememberScrollState())) },
            confirmButton = {
                TextButton(modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = {
                    dong()
                    when (g) {
                        CauPhien.MIC -> xinMic.launch(Manifest.permission.RECORD_AUDIO)
                        CauPhien.CHIA_SE -> if (s.coThongBao) moChup() else hoi = CauPhien.THONG_BAO
                        CauPhien.THONG_BAO -> xinThongBao.launch(Manifest.permission.POST_NOTIFICATIONS)
                        CauPhien.KHUNG_NOI -> moCaiDatKhungNoi(ctx)
                    }
                }) { Text(g.nutChinh, color = Nhan) }
            },
            dismissButton = {
                // Để sau không phải đồng ý. Riêng thông báo: vẫn mở hộp chia sẻ vì người dùng đã chọn chia sẻ.
                TextButton(modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = { dong(); if (g == CauPhien.THONG_BAO) moChup() }) { Text(g.nutPhu, color = Phu) }
            },
        )
    }

    Column(
        modifier = Modifier.fillMaxSize().background(Nen).safeDrawingPadding().imePadding().semantics { isTraversalGroup = true }.verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Live Assistant", color = Chu, fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.semantics { heading() })
            ChipTrangThai(s)
        }

        NutPhu(CauCaiDat.TIEU_DE) { ctx.startActivity(Intent(ctx, CaiDatActivity::class.java)) }

        // Phiên
        Khoi {
            CauPhien.dong(s)?.let {
                Text(it, color = Chu, fontSize = 17.sp, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            }
            // Câu hỏi đã chốt gần nhất (lượt nghe thật hoặc nhãn câu mẫu), để thấy bộ nhận dạng nghe ra gì
            s.cauHoiCuoi?.let { Text("“$it”", color = Phu, fontSize = 14.sp) }
            s.traLoiCuoi?.let { Text(it, color = Chu, fontSize = 15.sp) }
            CauPhien.loiTraLoi(s)?.let { Text(it, color = ChenChu, fontSize = 14.sp) }
            CauPhien.loiDoc(s)?.let { Text(it, color = ChenChu, fontSize = 14.sp) }
            CauPhien.tien(s)?.let { Text(it, color = Phu, fontSize = 13.sp) }
            if (s.phien == Phien.DANG_CHAY) {
                NutPhu(CauPhien.DUNG_PHIEN) { PhienChung.gui(SuKien.DungPhien) }
            } else {
                NutChinh(CauPhien.BAT_DAU) { PhienChung.gui(SuKien.BatDau); if (!s.coMic) hoi = CauPhien.MIC }
            }
            if (s.dangTraLoi) NutPhu(CauPhien.HUY_TRA_LOI) { PhienChung.gui(SuKien.HuyTraLoi) }
            when (s.nghe) {
                Nghe.DANG_NGHE, Nghe.NGHI_KHI_NOI -> NutPhu(CauPhien.TAM_NGHE) { PhienChung.gui(SuKien.TamNghe) }
                Nghe.TAM_DUNG -> NutPhu(CauPhien.TIEP_NGHE) { PhienChung.gui(SuKien.TiepNghe) }
                else -> {}
            }
        }

        // Nghe: micro, PhienNghe và gói nhận giọng vi-VN (MayGoi/CauGoi của la-voice)
        Khoi(tieuDe = "Nghe") {
            // L-61: chế độ nhận giọng theo đường thật đang dùng
            CauPhien.duong(s)?.let { d ->
                Text(CauPhien.NHOM_NHAN_GIONG, color = Phu, fontSize = 12.sp)
                Text(d, color = Chu, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                CauPhien.giaiThichDuong(s)?.let { Text(it, color = Phu, fontSize = 13.sp) }
                CauPhien.canhBaoCap(s)?.let { Text(it, color = ChenChu, fontSize = 13.sp) }
            }
            Text(CauPhien.oNghe(s), color = Chu, fontSize = 15.sp, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            // Chữ đang nghe được, chưa chốt thành câu hỏi (lead 21:25): chỉ trên màn
            s.chuDangNghe?.let { Text("“$it…”", color = Phu, fontSize = 15.sp, fontStyle = FontStyle.Italic) }
            if (!s.coMic) NutPhu(CauPhien.CHO_PHEP_MIC) { hoi = CauPhien.MIC }
            if (CauPhien.canThuLai(s)) NutPhu(CauPhien.THU_LAI) { PhienChung.thuLaiNghe() }
            if (MayGoi.choTai(s.goi)) {
                Text(CauPhien.GIAI_THICH_TAI, color = Phu, fontSize = 14.sp)
                NutPhu(CauGoi.NUT_TAI) { PhienChung.taiGoi() }
            }
            CauPhien.riengTu(s)?.let { Text(it, color = Phu, fontSize = 13.sp) }
        }

        // Nhìn: chia sẻ một app qua hộp Android
        Khoi(tieuDe = "Nhìn") {
            CauPhien.chiaSe(s)?.let { Text(it, color = if (s.chiaSe == ChiaSe.TOAN_MAN_HINH) NoiChu else Chu, fontSize = 15.sp) }
            if (s.dangChiaSe) {
                if (s.chiaSe != ChiaSe.MOT_APP) NutPhu(CauPhien.CHON_LAI) { ChupManHinhService.dung(); hoi = CauPhien.CHIA_SE }
                NutPhu(CauPhien.DUNG_CHIA_SE) { ChupManHinhService.dung() }
            } else if (s.phien == Phien.DANG_CHAY) {
                NutPhu(CauPhien.CHON_UNG_DUNG) { hoi = CauPhien.CHIA_SE }
            }
            CauPhien.thongBao(s)?.let { Text(it, color = Phu, fontSize = 13.sp) }
        }

        Khoi(tieuDe = "Khung nổi") {
            CauPhien.khungNoi(s)?.let { Text(it, color = Phu, fontSize = 14.sp) }
            NutPhu(if (s.khungNoi) CauPhien.TAT_KHUNG else CauPhien.BAT_KHUNG) {
                when {
                    s.khungNoi -> { KhungNoi.an(ctx); PhienChung.gui(SuKien.KhungNoi(false)) }
                    KhungNoi.hien(ctx) -> PhienChung.gui(SuKien.KhungNoi(true))
                    else -> hoi = CauPhien.KHUNG_NOI
                }
            }
        }

        // Dịch vụ trả lời: key nhập một lần (KeyActivity), chỉ hiện nhãn phiên bản
        Khoi(tieuDe = CauKey.O_DICH_VU) {
            Text(if (s.coKey) CauKey.daCo(s.nhanKey) else CauKey.CHUA_CO, color = Chu, fontSize = 15.sp)
            NutPhu(if (s.coKey) CauKey.NUT_NHAP_LAI else CauKey.NUT_NHAP) {
                ctx.startActivity(Intent(ctx, KeyActivity::class.java))
            }
        }

        // Bản thử: lượt trả lời mẫu đọc bằng giọng Google trên máy (DocTheoDoan), không mạng. Lượt từ micro cũng nhận câu mẫu.
        Khoi(tieuDe = "Bản thử") {
            Text(CauPhien.banThu(s), color = Phu, fontSize = 13.sp)
            OutlinedButton(
                onClick = { PhienChung.gui(SuKien.CauHoi(CauPhien.CAU_HOI_MAU, mau = true)) },
                enabled = s.phien == Phien.DANG_CHAY && !s.dangTraLoi && s.giong == true,
                border = BorderStroke(1.dp, Color(MauTroNang.VIEN_NUT)),
                modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
            ) { Text(CauPhien.NUT_THU, color = Chu) }
            if (soDo.dangChup) Text(dongSoDo(soDo), color = Phu, fontSize = 12.sp)
        }
    }
}

@Composable
private fun ChipTrangThai(s: TrangThaiPhien) {
    val (cham, nen, chu) = when (CauPhien.mau(s)) {
        CauPhien.Mau.NGHE -> Triple(NgheMau, O, Nhan)
        CauPhien.Mau.NOI -> Triple(Noi, NoiNen, NoiChu)
        CauPhien.Mau.CHEN -> Triple(Chen, NoiNen, ChenChu)
        CauPhien.Mau.TRUNG -> Triple(Phu, O, Phu)
    }
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        modifier = Modifier.semantics(mergeDescendants = true) {}.background(nen, RoundedCornerShape(999.dp)).border(1.dp, Vien, RoundedCornerShape(999.dp))
            .padding(horizontal = 10.dp, vertical = 6.dp),
    ) {
        Box(Modifier.size(8.dp).background(cham, CircleShape))
        Text(CauPhien.nhan(s), color = chu, fontSize = 13.sp)
    }
}

@Composable
private fun Khoi(tieuDe: String? = null, noiDung: @Composable ColumnScope.() -> Unit) {
    Column(
        modifier = Modifier.fillMaxWidth().background(Khoi, RoundedCornerShape(12.dp)).border(1.dp, Vien, RoundedCornerShape(12.dp))
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        tieuDe?.let { Text(it, color = Phu, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.semantics { heading() }) }
        noiDung()
    }
}

@Composable
private fun NutChinh(chu: String, bam: () -> Unit) = Button(
    onClick = bam,
    colors = ButtonDefaults.buttonColors(containerColor = NgheMau, contentColor = Color(MauTroNang.CHU_NUT)),
    modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
) { Text(chu, fontSize = 16.sp, fontWeight = FontWeight.SemiBold) }

@Composable
private fun NutPhu(chu: String, bam: () -> Unit) = OutlinedButton(
    onClick = bam,
    border = BorderStroke(1.dp, Color(MauTroNang.VIEN_NUT)),
    modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
) { Text(chu, color = Chu, fontSize = 15.sp) }
