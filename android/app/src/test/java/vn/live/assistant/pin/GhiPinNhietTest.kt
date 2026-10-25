package vn.live.assistant.pin

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files

class GhiPinNhietTest {
    @get:Rule val tmp = TemporaryFolder()
    private val base = 1_800_000_000_000L
    private var wall = base
    private var mono = 0L
    private var active = true
    private var enabled = true
    private var grant = GoPinNhiet("fixture", "T6_2c", base + GoPinNhiet.TOI_DA_MS)
    private var sample = MauPin(80, 312, 0, 1)
    private var readCount = 0
    private fun recorder(read: (() -> MauPin)? = null) = GhiPinNhiet(KhoPinNhiet(tmp.root.toPath()), { wall }, { mono },
        { active }, { if (enabled && wall < grant.hetHan) grant else null }, { readCount++; read?.invoke() ?: sample })
    private fun advance(ms: Long) { wall += ms; mono += ms }
    private fun paths() = tmp.root.resolve(KhoPinNhiet.THU_MUC).listFiles()?.toList() ?: emptyList()
    private fun rows() = paths().flatMap { it.readLines() }
    @Test fun disabledHoacNgoaiPhienKhongDocSensorKhongTaoFile() {
        val r = recorder(); enabled = false; r.tick(); enabled = true; active = false; r.tick(); r.close()
        assertEquals(0, readCount); assertTrue(paths().isEmpty()); assertFalse(tmp.root.resolve("pin-nhiet").exists())
    }
    @Test fun camNguonHoacPluggedKhongBietKhongGhi() {
        val r = recorder()
        for (plug in listOf(1,2,4,8,null)) { sample = sample.copy(plugged = plug); r.tick(); advance(60_000) }
        assertTrue(paths().isEmpty()); sample = sample.copy(plugged = 0); r.tick(); r.close(); assertEquals(1, rows().size)
    }
    @Test fun moi60GiayKhongGhiDoiHoacBuDonMau() {
        val r = recorder(); r.tick(); r.tick(); advance(59_999); r.tick(); assertEquals(1, rows().size)
        advance(1); r.tick(); assertEquals(2, rows().size)
        advance(10 * 60_000); r.tick(); assertEquals(3, rows().size); r.close()
        assertEquals("{\"level\":80,\"temperature\":312,\"plugged\":0,\"thermal_status\":1}", rows().first())
    }
    @Test fun thieuChiSoGiuaNullKhongTuDien0() {
        sample = MauPin(null, null, 0, null); val r = recorder(); r.tick(); r.close()
        assertEquals(listOf("{\"level\":null,\"temperature\":null,\"plugged\":0,\"thermal_status\":null}"), rows())
    }
    @Test fun sessionDungThuHoiGoKhongTuKhoiDongLaiRunCu() {
        val r = recorder(); r.tick(); active = false; advance(60_000); r.tick(); active = true; r.tick()
        assertEquals(1, rows().size)
        grant = grant.copy(runId = "fresh"); r.tick(); assertEquals(2, rows().size)
        enabled = false; advance(60_000); r.tick(); enabled = true; r.tick(); r.close(); assertEquals(2, rows().size)
    }
    @Test fun thuHoiTrongLucDocPinKhongTaoHoacGhiFile() {
        val r = recorder { active = false; sample }; r.tick(); r.close(); assertTrue(paths().isEmpty())
    }
    @Test fun hetHanGoThiDungGhiKhongSuaFlagSession() {
        val r = recorder(); r.tick(); advance(GoPinNhiet.TOI_DA_MS); r.tick(); r.close()
        assertEquals(1, rows().size); assertTrue(active); assertTrue(enabled)
    }
    @Test fun tranMonotonic2GioVa120MauDuWallBiDung() {
        val r = recorder(); repeat(130) { r.tick(); mono += 60_000 }; r.close(); assertEquals(120, rows().size)
    }
    @Test fun gioiHan2GioKhongPhuThuocSoMauHoacWall() {
        val r = recorder(); r.tick(); mono = GoPinNhiet.TOI_DA_MS; r.tick(); r.close()
        assertEquals(1, rows().size)
    }
    @Test fun loiKhoChiTatPhepDoKhongDoiPhienHoacGo() {
        val dir = Files.createDirectory(tmp.root.toPath().resolve("pin-nhiet"))
        Files.setPosixFilePermissions(dir, java.nio.file.attribute.PosixFilePermissions.fromString("rwxr-xr-x"))
        val r = recorder(); r.tick(); r.close()
        assertTrue(active); assertTrue(enabled); assertTrue(rows().isEmpty())
    }
    @Test fun monoLuiVaCloseKhongChoPhatLaiRun() {
        val r = recorder(); r.tick(); mono = -1; r.tick(); mono = 60_000; r.tick(); r.close(); mono += 60_000; r.tick()
        assertEquals(1, rows().size)
    }
    @Test fun restartRecorderKhongNoiFileRunCu() {
        recorder().use { it.tick() }; advance(60_000); recorder().use { it.tick() }
        assertEquals(1, paths().size); assertEquals(1, rows().size)
    }
}
