package vn.live.assistant.bimat

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import vn.live.assistant.caidat.CauCaiDat
import vn.live.assistant.phien.TrangThaiPhien

/** Dùng chung ở Cài đặt và màn key: mở xác nhận, sau đó Xác nhận xóa key mới xóa. */
@Composable
fun NutXoaKeyHaiBuoc(kho: KhoKey, trangThai: TrangThaiPhien,
                     layTrangThai: () -> TrangThaiPhien, sauKhiXoa: () -> Unit) {
    val docTrangThai by rememberUpdatedState(layTrangThai)
    val dieuKhien = remember(kho) { XacNhanXoaKey({ XacNhanXoaKey.coTheXoa(docTrangThai()) }, kho::xoa) }
    var hoi by remember { mutableStateOf(false) }
    var bao by remember { mutableStateOf<String?>(null) }
    val duocXoa = XacNhanXoaKey.coTheXoa(trangThai)
    LaunchedEffect(duocXoa) {
        if (!duocXoa && hoi) { dieuKhien.huy(); hoi = false; bao = CauCaiDat.lyDoBan(trangThai) }
    }
    if (kho.coKey()) {
        OutlinedButton(onClick = {
            bao = null
            if (dieuKhien.batDau()) hoi = true else bao = CauCaiDat.lyDoBan(docTrangThai())
        }, enabled = duocXoa, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(CauKey.NUT_XOA) }
        if (!duocXoa) Text(CauCaiDat.lyDoBan(trangThai), color = MaterialTheme.colorScheme.onSurface)
    }
    bao?.let { Text(it, color = MaterialTheme.colorScheme.onSurface) }
    if (hoi) AlertDialog(
        onDismissRequest = { dieuKhien.huy(); hoi = false; bao = CauCaiDat.DA_HUY_XOA },
        title = { Text(CauCaiDat.XOA_TIEU_DE) },
        text = { Text(CauCaiDat.XOA_NOI_DUNG, modifier = Modifier.verticalScroll(rememberScrollState())) },
        confirmButton = { TextButton(modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = {
            val ketQua = dieuKhien.xacNhan(); hoi = false
            bao = when (ketQua) {
                KetQuaXoaKey.DA_XOA -> CauKey.DA_XOA
                KetQuaXoaKey.LOI -> CauKey.loi("xoa_loi")
                else -> CauCaiDat.lyDoBan(docTrangThai())
            }
            if (ketQua == KetQuaXoaKey.DA_XOA) sauKhiXoa()
        }) { Text(CauCaiDat.XAC_NHAN_XOA) } },
        dismissButton = { TextButton(modifier = Modifier.sizeIn(minWidth = 48.dp, minHeight = 48.dp), onClick = {
            dieuKhien.huy(); hoi = false; bao = CauCaiDat.DA_HUY_XOA
        }) { Text(CauCaiDat.HUY) } },
    )
}
