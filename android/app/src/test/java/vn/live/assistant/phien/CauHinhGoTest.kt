package vn.live.assistant.phien

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.time.OffsetDateTime

/** Tệp GO đọc bằng RunBudget.fromGoJson của la-brain (schema version 1) + kiểm hạn dùng tại thời điểm đọc. */
class CauHinhGoTest {
    private val bayGio = OffsetDateTime.parse("2026-10-24T11:00:00+07:00").toInstant().toEpochMilli()

    @Test fun docDungDangVaGiuHanDung() {
        val r = CauHinhGo.doc("""{"version":1,"run_id":"a3-smoke-20261024","cap_vnd":"300","go_ref":"L-60-a3-1","het_han":"2026-10-24T18:00:00+07:00"}""", bayGio)!!
        assertEquals("a3-smoke-20261024", r.runId); assertEquals("300", r.capVnd); assertEquals("L-60-a3-1", r.goRef)
        assertEquals(OffsetDateTime.parse("2026-10-24T18:00:00+07:00").toInstant().toEpochMilli(), r.expiresAtMillis)
        assertEquals(null, CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"300","go_ref":"g"}""", bayGio)!!.expiresAtMillis)
    }

    @Test fun thieuSaiHetHanHoacTruongLaThiKhong() {
        assertNull(CauHinhGo.doc("", bayGio))
        assertNull(CauHinhGo.doc("""{"run_id":"r","cap_vnd":"300","go_ref":"g"}""", bayGio))                        // thiếu version
        assertNull(CauHinhGo.doc("""{"version":2,"run_id":"r","cap_vnd":"300","go_ref":"g"}""", bayGio))
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"300"}""", bayGio))                         // thiếu go_ref
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r k","cap_vnd":"300","go_ref":"g"}""", bayGio))
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"0","go_ref":"g"}""", bayGio))
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"5000.01","go_ref":"g"}""", bayGio))
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"1e2","go_ref":"g"}""", bayGio))            // không số mũ
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"300","go_ref":"g","het_han":"2026-10-24T10:59:59+07:00"}""", bayGio))
        assertNull(CauHinhGo.doc("""{"version":1,"run_id":"r","cap_vnd":"300","go_ref":"g","key":"x"}""", bayGio))  // trường lạ
    }
}
