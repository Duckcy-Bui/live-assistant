package vn.live.assistant

import android.app.Application
import vn.live.assistant.pin.PinNhietAndroid

/** Chỉ dọn file pin/nhiệt quá hạn của app, kể cả không mở phiên hoặc GO đang tắt. */
class LiveAssistantApp : Application() {
    override fun onCreate() {
        super.onCreate()
        PinNhietAndroid.donKhiMo(this)
    }
}
