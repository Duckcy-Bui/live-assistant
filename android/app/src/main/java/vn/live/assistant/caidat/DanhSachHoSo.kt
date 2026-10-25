package vn.live.assistant.caidat

import vn.live.assistant.brain.StreamJson

/** Chỉ metadata hiển thị, không dùng ProfileCatalog/prompt để tạo câu trả lời. */
data class HoSoHienThi(val id: String, val ten: String)
class DanhSachHoSo(val macDinh: String, val muc: List<HoSoHienThi>) {
    init {
        require(muc.isNotEmpty() && muc.map { it.id }.distinct().size == muc.size)
        require(muc.all { it.id.isNotBlank() && it.ten.isNotBlank() })
        require(muc.any { it.id == macDinh })
    }
    fun lay(id: String?) = muc.firstOrNull { it.id == id }
    companion object {
        fun doc(json: String): DanhSachHoSo {
            val d = StreamJson.parse(json) as? Map<*, *> ?: error("invalid_profile_list")
            require(d.keys == setOf("schema_version", "default_profile", "manifest_sha256", "items"))
            require((d["schema_version"] as? StreamJson.Number)?.raw == "1")
            val sha = d["manifest_sha256"] as? String ?: error("invalid_manifest_hash")
            require(sha.length == 64 && sha.all { it in '0'..'9' || it in 'a'..'f' })
            val items = (d["items"] as? List<*>)?.map { item ->
                val m = item as? Map<*, *> ?: error("invalid_profile_item")
                require(m.keys == setOf("id", "name"))
                HoSoHienThi(m["id"] as? String ?: error("invalid_profile_id"),
                    m["name"] as? String ?: error("invalid_profile_name"))
            } ?: error("invalid_profile_items")
            return DanhSachHoSo(d["default_profile"] as? String ?: error("invalid_default_profile"), items)
        }
    }
}

/** Chỉ ghi một ID mặc định; không có trường tiền, GO, key hoặc prompt. */
interface LuuHoSoMacDinh {
    fun doc(): String?
    fun ghi(id: String): Boolean
}
enum class LoiDocCaiDat { KHONG_DOC_DUOC, HO_SO_KHONG_CON }
data class CaiDatDaDoc(val dangChon: HoSoHienThi, val daLuu: HoSoHienThi?, val loi: LoiDocCaiDat? = null)
class ChonHoSoMacDinh(private val danhSach: DanhSachHoSo, private val luu: LuuHoSoMacDinh) {
    fun doc(): CaiDatDaDoc {
        val macDinh = danhSach.lay(danhSach.macDinh)!!
        val id = try { luu.doc() } catch (_: Exception) {
            return CaiDatDaDoc(macDinh, null, LoiDocCaiDat.KHONG_DOC_DUOC)
        }
        if (id == null) return CaiDatDaDoc(macDinh, null)
        val co = danhSach.lay(id) ?: return CaiDatDaDoc(macDinh, null, LoiDocCaiDat.HO_SO_KHONG_CON)
        return CaiDatDaDoc(co, co)
    }
    fun ghi(id: String): Boolean = danhSach.lay(id) != null && runCatching { luu.ghi(id) }.getOrDefault(false)
}
