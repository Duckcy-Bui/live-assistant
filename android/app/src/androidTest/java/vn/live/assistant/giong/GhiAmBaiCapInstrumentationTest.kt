package vn.live.assistant.giong

import org.junit.Assert.*
import org.junit.Test

/** Regression chạy bằng Regex/ICU thật trên Android; không micro, socket, cờ hay kho âm. */
class GhiAmBaiCapInstrumentationTest {
    @Test fun khoiTaoVaDocCoBangAndroidIcu() {
        // Bản cũ chết ngay lúc khởi tạo singleton với PatternSyntaxException trên Android.
        assertFalse(GhiAmBaiCap.hello("chung").containsKey("record_test"))
        assertFalse(GhiAmBaiCap.docCo(null))
        assertTrue(GhiAmBaiCap.docCo("""{"record_test":true}"""))
        assertFalse(GhiAmBaiCap.docCo("""{"record_test":false}"""))
        assertFalse(GhiAmBaiCap.docCo("""{"record_test":"true"}"""))
        assertFalse(GhiAmBaiCap.docCo("""{"record_test":true}}"""))
        assertFalse(GhiAmBaiCap.docCo("""{"record_test":true,"record_test":true}"""))
        assertTrue(GhiAmBaiCap.caHopLe("W01"))
        assertTrue(GhiAmBaiCap.caHopLe("W30"))
        assertFalse(GhiAmBaiCap.caHopLe("W31"))
    }
}
