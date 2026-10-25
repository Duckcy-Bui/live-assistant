package vn.live.assistant.giong

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.nio.file.Files

/** Cờ giả/file tạm/kênh giả, không mở micro, socket hoặc ghi âm thật. */
class GhiAmBaiCapTest {
    @get:Rule val temp = TemporaryFolder()

    @Test fun coMacDinhTatChiNhanBooleanDungSchema() {
        assertTrue(GhiAmBaiCap.docCo("""{"record_test":true}"""))
        assertTrue(GhiAmBaiCap.docCo("  { \n \"record_test\" : true } \n"))
        for (s in listOf(null, "", "{}", "true", """{"record_test":false}""",
            """{"record_test":"true"}""", """{"record_test":1}""", """{"record_test":null}""",
            """{"record_test":false,"record_test":true}""", """{"record_test":true,"owner_q6_approved":true}""",
            """{"record_test":true} OWNER_FIXTURE""", " ".repeat(257) + """{"record_test":true}""")) {
            assertFalse(GhiAmBaiCap.docCo(s))
        }
    }

    @Test fun coKhongNhanNgoacThieuDuVaHelloCapMacDinhKhongGhiAm() {
        // Đường A4 cáp cũng khởi tạo helper dù recordTest=false; không cần mở micro/WS.
        assertFalse(GhiAmBaiCap.hello("chung").containsKey("record_test"))
        assertTrue(GhiAmBaiCap.docCo("""{ "record_test" : true }"""))
        for (text in listOf("\"record_test\":true}", "{\"record_test\":true",
            "{{\"record_test\":true}}", "{\"record_test\":true}}", "{\"record_test\":true}{}")) {
            assertFalse(text, GhiAmBaiCap.docCo(text))
        }
    }

    @Test fun coTepKhongCoSaiDangLonSymlinkDeuTatVaKhongTaoFile() {
        val absent = File(temp.root, "missing.json")
        assertFalse(GhiAmBaiCap.docCoTep(absent)); assertFalse(absent.exists())
        val f = temp.newFile("record-test.json")
        f.writeText("""{"record_test":true}""")
        assertTrue(GhiAmBaiCap.docCoTep(f))
        val link = File(temp.root, "alias.json")
        Files.createSymbolicLink(link.toPath(), f.toPath())
        assertFalse(GhiAmBaiCap.docCoTep(link))
        assertFalse(GhiAmBaiCap.docCoTep(temp.root))
        f.writeText("OWNER_FIXTURE"); assertFalse(GhiAmBaiCap.docCoTep(f))
        assertEquals("OWNER_FIXTURE", f.readText())
        f.writeText(" ".repeat(257) + """{"record_test":true}""")
        assertFalse(GhiAmBaiCap.docCoTep(f))
    }

    @Test fun helloCuKhongCoOptInNeuKhongBatCo() {
        val expected = """{"type":"hello","proto":1,"profile":"code","client":"a3"}"""
        assertEquals(expected, JsonPhang.viet(GhiAmBaiCap.hello("code")))
        assertEquals(expected, JsonPhang.viet(GhiAmBaiCap.hello("code", false)))
        val optIn = JsonPhang.doc(JsonPhang.viet(GhiAmBaiCap.hello("code", true)))!!
        assertEquals(true, optIn["record_test"])
        assertEquals(setOf("type", "proto", "profile", "client", "record_test"), optIn.keys)
        assertFalse(optIn.containsKey("case_id"))
    }

    @Test fun ackTrueChiLaArmedKhiCoOptInVaDungBooleanProto() {
        val ready = JsonPhang.doc("""{"type":"ready","proto":1,"record_test":true}""")!!
        assertTrue(GhiAmBaiCap.armed(true, ready))
        assertFalse(GhiAmBaiCap.armed(false, ready))
        for (raw in listOf("""{"type":"ready","proto":1}""", """{"type":"ready","proto":1,"record_test":false}""",
            """{"type":"ready","proto":1,"record_test":"true"}""", """{"type":"ready","proto":1,"record_test":1}""",
            """{"type":"ready","proto":1,"record_test":null}""", """{"type":"ready","proto":2,"record_test":true}""",
            """{"type":"ready","proto":1.0,"record_test":true}""", """{"type":"other","proto":1,"record_test":true}""")) {
            assertFalse(GhiAmBaiCap.armed(true, JsonPhang.doc(raw)!!))
        }
    }

    @Test fun markerDungCaTruocMoNgheChiKhiCoVaAckTrue() {
        for (co in listOf(false, true)) for (ack in listOf(null, false, true)) {
            val kenh = KenhGia(); val mic = MicGia(); val gio = HenGioGia()
            val ready = linkedMapOf<String, Any?>("type" to "ready", "proto" to 1L)
            if (ack != null) ready["record_test"] = ack
            val armed = GhiAmBaiCap.armed(co, ready)
            val cau = listOf(CauThu("W01", "chung", "REFERENCE_NEVER_SEND"), CauThu("W30", "code", "REFERENCE_NEVER_SEND"))
            val b = BaiDocCap(kenh, mic, gio, { gio.bayGio }, cau, recordTest = armed, hien = { _, _ -> }) {}
            b.batDau()
            assertEquals(listOf("listen:false", "profile"), kenh.loai())
            var profile = kenh.gui.last()
            assertEquals(if (armed) "W01" else null, profile["case_id"])
            assertEquals("chung", profile["profile"])
            gio.chay(1500)
            assertEquals("listen:true", kenh.loai().last())
            kenh.ban(SuKienCap.BoQua("no_speech")); gio.chay(1000)
            profile = kenh.gui.last()
            assertEquals("profile", profile["type"])
            assertEquals(if (armed) "W30" else null, profile["case_id"])
            assertEquals("code", profile["profile"])
            assertFalse(kenh.gui.toString().contains("REFERENCE_NEVER_SEND"))
            b.dung()
        }
    }

    @Test fun chiW01DenW30KhongTrungKhiBatGhiAm() {
        val cau = (1..30).map { CauThu("W%02d".format(it), "chung", "") }
        assertTrue(GhiAmBaiCap.boCauHopLe(cau))
        for (id in listOf("W00", "W31", "W1", "w01", "W01\n", "OWNER_FIXTURE", "../W01")) {
            assertFalse(GhiAmBaiCap.caHopLe(id))
            val kenh = KenhGia(); val mic = MicGia(); val gio = HenGioGia()
            try {
                BaiDocCap(kenh, mic, gio, { 0L }, listOf(CauThu(id, "chung", "")), recordTest = true, hien = { _, _ -> }) {}
                fail("phải từ chối mã ca lạ")
            } catch (e: IllegalArgumentException) { assertEquals("invalid_record_test_cases", e.message) }
            assertTrue(kenh.gui.isEmpty()); assertNull(mic.nhan)
        }
        assertFalse(GhiAmBaiCap.boCauHopLe(emptyList()))
        assertFalse(GhiAmBaiCap.boCauHopLe(cau + cau.first()))
    }
}
