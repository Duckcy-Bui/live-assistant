package vn.live.assistant.brain.memory

import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test

class SummarySourceFilterTest {
    @Test fun vectorPythonVaCongPCThatKhongBiNoi() {
        val text=javaClass.classLoader!!.getResourceAsStream("brain/memory-source-v1.json")!!.bufferedReader().use { it.readText() }
        val doc=JsonParser.parseString(text).asJsonObject
        assertEquals("summary-source-v1",doc["policy"].asString)
        val cases=doc["cases"].asJsonArray
        assertEquals(65,cases.size())
        for(item in cases) {
            val c=item.asJsonObject; val name=c["name"].asString
            val input=if(c["input"].isJsonNull) null else c["input"].asString
            val got=SummarySourceFilter.inspect(input); val expected=c["expected"].asJsonObject
            assertEquals(name,expected["can_send"].asBoolean,got.canSend)
            assertEquals(name,expected["redacted"].asString,got.redactedText)
            assertEquals(name,expected["reasons"].asJsonArray.map{it.asString}.toSet(),got.reasons.map{it.name}.toSet())
            assertEquals(name,if(expected["sendable"].isJsonNull) null else expected["sendable"].asString,got.sendableText)
            if(!c["pc"].asJsonObject["allowed"].asBoolean) assertFalse("PC rejected $name",got.canSend)
        }
    }
    @Test fun secretsBlockedEvenAfterMaskAndResultDoesNotEcho() {
        for(source in listOf("mật khẩu là fixture-value", "token=fixture-value", "OTP 123456",
            "fixture@example.invalid", "4111111111111111", "Cookie: fixture=value")) {
            val r=SummarySourceFilter.inspect(source)
            assertFalse(r.canSend); assertNull(r.sendableText)
            assertTrue(r.redactedText.contains(SummarySourceFilter.MASK))
            assertFalse(r.toString().contains(source))
        }
        val credential=SummarySourceFilter.inspect("password: \"fixture one\nfixture two\"")
        assertEquals(SummarySourceFilter.MASK,credential.redactedText)
        try { (credential.reasons as MutableSet).clear(); fail("mutable reasons") } catch(_:UnsupportedOperationException){}
    }
    @Test fun safeVietnameseNumbersAndTechnicalDiscussionStayUseful() {
        for(source in listOf("Đã sửa phần đăng nhập; tiếp theo kiểm thử.", "OTP hết hạn sau 30 giây",
            "240 token đầu ra", "Mã đơn 123456", "4111111111111112", "Giá 1.234,56 đồng", "Đừng ghi mật khẩu")) {
            val r=SummarySourceFilter.inspect(source)
            assertTrue(source,r.canSend); assertEquals(source,r.sendableText)
        }
    }
    @Test fun nfcWhitespaceSurrogateAndControls() {
        val nfd=java.text.Normalizer.normalize("  Mật khẩu là giả lập  ",java.text.Normalizer.Form.NFD)
        assertFalse(SummarySourceFilter.inspect(nfd).canSend)
        val safe=java.text.Normalizer.normalize("Đã sửa lỗi",java.text.Normalizer.Form.NFD)
        assertEquals("Đã sửa lỗi",SummarySourceFilter.inspect("\u0085\u00a0$safe\t").sendableText)
        for(source in listOf("a\rsecret", "a\u0000b", "\uD800", "\uDC00", "a\uD800b")) {
            val r=SummarySourceFilter.inspect(source)
            assertEquals(setOf(SummaryBlockReason.INVALID_TEXT),r.reasons)
            assertEquals(SummarySourceFilter.MASK,r.redactedText)
        }
        assertEquals("🌱",SummarySourceFilter.inspect("🌱").sendableText)
    }
    @Test fun sourceMessagesAreCheckedTogetherAndBoundedBeforeJoining() {
        val r=SummarySourceFilter.inspectMessages(listOf("Đã làm xong", "mật khẩu", "= fixture-value"))
        assertFalse(r.canSend); assertNull(r.sendableText)
        assertEquals("Một\nHai",SummarySourceFilter.inspectMessages(listOf("Một", "Hai")).sendableText)
        assertTrue(SummarySourceFilter.inspectMessages(List(40){""}).canSend)
        assertEquals(setOf(SummaryBlockReason.TOO_LONG),SummarySourceFilter.inspectMessages(List(41){""}).reasons)
        assertTrue(SummarySourceFilter.inspectMessages(listOf("🌱".repeat(11999), "")).canSend)
        assertFalse(SummarySourceFilter.inspectMessages(listOf("🌱".repeat(12000), "")).canSend)
        assertEquals(setOf(SummaryBlockReason.TOO_LONG),SummarySourceFilter.inspectMessages(listOf("x".repeat(1_000_000))).reasons)
    }
    @Test fun boundedResourceAndUnicodeCodePointsNotUtf16() {
        assertTrue(SummarySourceFilter.inspect("🌱".repeat(12000)).canSend)
        assertEquals(setOf(SummaryBlockReason.TOO_LONG),SummarySourceFilter.inspect("🌱".repeat(12001)).reasons)
        assertEquals(setOf(SummaryBlockReason.TOO_LONG),SummarySourceFilter.inspect("x".repeat(1_000_000)).reasons)
        // Dãy dài nhưng trong hạn: không recursion theo số thẻ, không ném StackOverflow.
        assertFalse(SummarySourceFilter.inspect("1".repeat(12000)).canSend)
        assertTrue(SummarySourceFilter.inspect("1 ".repeat(6000)).canSend)
    }
    @Test fun cardLuhnAndLabelsAndOtpBoundaries() {
        for(s in listOf("4111 1111 1111 1111", "4111-1111-1111-1111", "số thẻ 4111111111111112")) {
            assertTrue(SummaryBlockReason.CARD in SummarySourceFilter.inspect(s).reasons)
        }
        for(s in listOf("OTP 123456789", "OTP 123", "Số vé 123456")) assertTrue(s,SummarySourceFilter.inspect(s).canSend)
        for(s in listOf("mã xác thực: 12-34-56", "PIN 1234", "mã xác minh 12345678")) assertFalse(s,SummarySourceFilter.inspect(s).canSend)
    }
    @Test fun maskRegionsOverlapAndMultipleReasons() {
        val r=SummarySourceFilter.inspect("Gửi fixture@example.invalid; OTP 123456; xong.")
        assertEquals("Gửi [ĐÃ CHE]; [ĐÃ CHE]; xong.",r.redactedText)
        assertEquals(setOf(SummaryBlockReason.EMAIL,SummaryBlockReason.OTP),r.reasons)
        val overlap=SummarySourceFilter.inspect("password: fixture@example.invalid")
        assertEquals(SummarySourceFilter.MASK,overlap.redactedText)
        assertTrue(overlap.reasons.containsAll(setOf(SummaryBlockReason.PC_UNSAFE,SummaryBlockReason.CREDENTIAL,SummaryBlockReason.EMAIL)))
    }
}
