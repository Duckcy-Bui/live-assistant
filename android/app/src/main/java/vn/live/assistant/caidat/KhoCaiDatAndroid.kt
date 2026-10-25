package vn.live.assistant.caidat

import android.content.Context

class KhoCaiDatAndroid(ctx: Context) : LuuHoSoMacDinh {
    private val prefs = ctx.applicationContext.getSharedPreferences("cai-dat-v1", Context.MODE_PRIVATE)
    override fun doc(): String? = prefs.getString("ho_so_mac_dinh", null)
    override fun ghi(id: String): Boolean = prefs.edit().putString("ho_so_mac_dinh", id).commit()
}
