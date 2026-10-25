package vn.live.assistant.pin

import org.junit.Assert.*
import org.junit.Test

class MauPinTest {
    private val legacy="{\"level\":80,\"temperature\":312,\"plugged\":0,\"thermal_status\":null}"
    private fun invalid(text: String) { try { MauPin.docJson(text); fail("must reject") } catch (_: Exception) {} }
    @Test fun legacyBonTruongDocDuocKhongCheThoiGianTuNhip() {
        val m=MauPin.docJson(legacy)
        assertEquals(1,m.schemaVersion); assertEquals(MauPin(80,312,0,null),m)
        assertNull(m.elapsedMs); assertNull(m.wallMs)
    }
    @Test fun v2RoundTripClockLonVaChiSoNull() {
        for (m in listOf(MauPin(null,null,0,null,0,1_800_000_000_000),
            MauPin(100,Int.MIN_VALUE,0,6,Long.MAX_VALUE,Long.MAX_VALUE))) {
            assertEquals(m,MauPin.docJson(m.json())); assertEquals(2,MauPin.docJson(m.json()).schemaVersion)
            assertTrue(m.json().toByteArray().size<=MauPin.TOI_DA_DONG_BYTES)
        }
    }
    @Test fun v2KhongChapNhanClockThieuNullAmSaiKieuHoacTruongLa() {
        val ok=MauPin(80,312,0,1,60_000,1_800_000_000_000).json()
        for (bad in listOf(ok.replace("\"elapsed_ms\":60000,",""),ok.replace("\"wall_ms\":1800000000000,",""),
            ok.replace("60000","null"),ok.replace("60000","-1"),ok.replace("60000","true"),
            ok.replace("60000","60000.0"),ok.replace("60000","6e4"),ok.replace("60000","\"60000\""),
            ok.replace("60000","9223372036854775808"),ok.replace("\"schema_version\":2","\"schema_version\":1"),
            ok.replace("\"level\":80","\"level\":true"),ok.replace("\"plugged\":0","\"plugged\":2"),
            ok.replace("\"thermal_status\":1","\"thermal_status\":7"),ok.replace("}",",\"extra\":1}"),
            ok.replace("}",",\"wall_ms\":1}"))) invalid(bad)
    }
    @Test fun writerV2KhongTuGiaThoiGianChoLegacyHoacClockSai() {
        for(m in listOf(MauPin(80,312,0,1),MauPin(80,312,0,1,-1,1),MauPin(80,312,0,1,1,-1))) {
            try { m.json(); fail("missing time must not serialize") } catch (_: IllegalArgumentException) {}
        }
    }
}
