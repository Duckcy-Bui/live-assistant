package vn.live.assistant.bimat

import android.content.ClipboardManager
import android.content.Context
import android.os.Bundle
import android.view.View
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import vn.live.assistant.phien.PhienChung

/**
 * Màn nhập key một lần (android-a3-go-request mục 2). FLAG_SECURE: không chụp màn hình, không hiện trong danh sách app
 * gần đây. Tắt tự điền cho cả màn. Ô key dạng mật khẩu, tắt gợi ý bàn phím, giữ bằng remember (KHÔNG rememberSaveable:
 * key không vào saved-instance state). Lưu xong xoá ô và xoá bộ nhớ tạm (không hứa trên màn hình, 6.4). Không log gì.
 */
class KeyActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        window.decorView.importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
        val kho = PhienChung.khoKey(this)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(background = Color(0xFF101214), surface = Color(0xFF15181B))) {
                ManKey(kho, nhanDau = kho.nhan(), xongXoaBoNhoTam = {
                    getSystemService(ClipboardManager::class.java)?.clearPrimaryClip()
                }, xong = { PhienChung.capNhatKey(this); finish() })
            }
        }
    }
}

@Composable
private fun ManKey(kho: KhoKey, nhanDau: String?, xongXoaBoNhoTam: () -> Unit, xong: () -> Unit) {
    var key by remember { mutableStateOf("") }
    var nhan by remember { mutableStateOf(nhanDau ?: "") }
    var bao by remember { mutableStateOf<String?>(null) }
    val chu = Color(0xFFE8EAED); val phu = Color(0xFFA3AAB4)
    Column(
        Modifier.fillMaxSize().background(Color(0xFF101214)).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(CauKey.TIEU_DE, color = chu, fontSize = 20.sp)
        Text(CauKey.GIAI_THICH, color = phu, fontSize = 14.sp)
        OutlinedTextField(
            value = key, onValueChange = { key = it }, label = { Text(CauKey.O_KEY) }, singleLine = true,
            visualTransformation = PasswordVisualTransformation(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, autoCorrectEnabled = false),
            modifier = Modifier.fillMaxWidth(),
        )
        OutlinedTextField(
            value = nhan, onValueChange = { nhan = it.trim() }, label = { Text(CauKey.O_NHAN) }, singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Ascii, autoCorrectEnabled = false),
            modifier = Modifier.fillMaxWidth(),
        )
        bao?.let { Text(it, color = Color(0xFFF2B48A), fontSize = 14.sp) }
        Button(
            onClick = {
                val mang = key.toCharArray()
                val loi = kho.luu(mang, nhan)          // mảng bị xoá về 0 trong luu()
                if (loi == null) { key = ""; xongXoaBoNhoTam(); bao = CauKey.daLuu(nhan); xong() } else bao = CauKey.loi(loi)
            },
            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2F8F84), contentColor = chu),
            modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
        ) { Text(CauKey.NUT_LUU) }
        if (kho.coKey()) OutlinedButton(onClick = {
            key = ""
            // Chỉ báo/thoát khi bản key trong app đã xóa thật; không xong thì ở lại, không biến lỗi thành thành công
            if (kho.xoa()) { bao = CauKey.DA_XOA; xong() } else bao = CauKey.loi("xoa_loi")
        },
            modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(CauKey.NUT_XOA, color = chu) }
        OutlinedButton(onClick = { key = ""; xong() }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
            Text(CauKey.NUT_DE_SAU, color = chu)
        }
    }
}
