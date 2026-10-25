package vn.live.assistant.caidat

import org.junit.Assert.*
import org.junit.Test

private class LuuGia(var id: String? = null, var choGhi: Boolean = true) : LuuHoSoMacDinh {
    var soGhi = 0
    override fun doc() = id
    override fun ghi(id: String): Boolean { soGhi++; if (choGhi) this.id = id; return choGhi }
}
class ChonHoSoMacDinhTest {
    // Mặc định cố ý không phải mục đầu: app không được suy mặc định từ thứ tự.
    private val ds = DanhSachHoSo("chung", listOf(HoSoHienThi("code", "Code"), HoSoHienThi("chung", "Chung")))
    @Test fun chuaCoBanLuuHienMacDinhNhungKhongBaoDaLuu() {
        val kho = LuuGia(); val c = ChonHoSoMacDinh(ds, kho).doc()
        assertEquals("chung", c.dangChon.id); assertNull(c.daLuu); assertNull(c.loi); assertEquals(0, kho.soGhi)
    }
    @Test fun luuVaMoLaiChiGhiIdHopLe() {
        val kho = LuuGia(); val c = ChonHoSoMacDinh(ds, kho)
        assertFalse(c.ghi("unknown")); assertEquals(0, kho.soGhi)
        assertTrue(c.ghi("code")); assertEquals("code", ChonHoSoMacDinh(ds, kho).doc().daLuu!!.id)
        assertTrue(c.ghi(ds.macDinh)); assertEquals("chung", ChonHoSoMacDinh(ds, kho).doc().daLuu!!.id)
    }
    @Test fun luuLoiGiuBanCuKhongBaoMacDinhDaLuu() {
        val kho = LuuGia("code", false); val c = ChonHoSoMacDinh(ds, kho)
        assertFalse(c.ghi("chung")); assertEquals("code", c.doc().daLuu!!.id)
    }
    @Test fun idCuKhongConThiChuaCoHoSoDaXacNhanVaKhongGhiDe() {
        val kho = LuuGia("old-id"); val c = ChonHoSoMacDinh(ds, kho).doc()
        assertEquals(LoiDocCaiDat.HO_SO_KHONG_CON, c.loi)
        assertNull(c.daLuu); assertEquals("chung", c.dangChon.id); assertEquals(0, kho.soGhi)
    }
    @Test fun docLoiPhaiBaoChuaXacNhanKhongFakeBanLuu() {
        val kho = object : LuuHoSoMacDinh {
            override fun doc(): String? = error("fixture-read-error")
            override fun ghi(id: String) = error("must-not-write")
        }
        val c = ChonHoSoMacDinh(ds, kho).doc()
        assertEquals(LoiDocCaiDat.KHONG_DOC_DUOC, c.loi); assertNull(c.daLuu); assertEquals("chung", c.dangChon.id)
    }
    @Test fun ghiNemLoiKhongThanhCongGia() {
        val kho = object : LuuHoSoMacDinh {
            override fun doc() = "code"
            override fun ghi(id: String): Boolean = error("fixture-write-error")
        }
        assertFalse(ChonHoSoMacDinh(ds, kho).ghi("chung"))
    }
    @Test fun docCatalogMetadataStrictVaKhongNhanCatalogPrompt() {
        val sha = "a".repeat(64)
        fun raw(items: String, default: String = "chung") =
            """{"schema_version":1,"manifest_sha256":"$sha","default_profile":"$default","items":$items}"""
        val good = """[{"id":"code","name":"Code"},{"id":"chung","name":"Chung"}]"""
        assertEquals("Chung", DanhSachHoSo.doc(raw(good)).lay("chung")!!.ten)
        for (bad in listOf(raw(good, "missing"),raw("[]"),raw("""[{"id":"chung","name":" "}]"""),
            raw("""[{"id":"chung","name":"Chung"},{"id":"chung","name":"Trùng"}]"""),
            raw(good).replace("\"schema_version\":1", "\"schema_version\":true"),
            raw(good).replace("\"items\":", "\"prompt\":\"not-for-ui\",\"items\":"))) {
            try { DanhSachHoSo.doc(bad); fail("invalid metadata must fail") } catch (_: IllegalArgumentException) {}
        }
    }
}
