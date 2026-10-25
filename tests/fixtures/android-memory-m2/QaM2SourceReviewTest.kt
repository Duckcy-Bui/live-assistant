package vn.live.assistant.brain.memory

import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test
import java.text.Normalizer

/** Chỉ dữ liệu giả; inject vào archive QA, không sửa nhánh brain. */
class QaM2SourceReviewTest {
    private fun invariant(id: String, r: SummarySourceCheck) {
        assertEquals(id, r.reasons.isEmpty(), r.canSend)
        assertEquals(id, if (r.canSend) r.redactedText else null, r.sendableText)
        assertFalse(id, r.toString().contains("fixture@example.invalid"))
    }
    @Test(timeout=15000) fun pcActualUnicodeDifferential() {
        val data=javaClass.classLoader!!.getResourceAsStream("brain/qa-m2-pc.json")!!.bufferedReader().use{it.readText()}
        val rows=JsonParser.parseString(data).asJsonObject["cases"].asJsonArray
        var blocked=0
        for (raw in rows) {
            val row=raw.asJsonObject; val id=row["id"].asString
            val r=SummarySourceFilter.inspect(row["input"].asString)
            invariant(id,r)
            if(row["pc_rejected"].asBoolean) { assertFalse(id,r.canSend); assertNull(id,r.sendableText); blocked++ }
        }
        println("QA_M2_PC rows=${rows.size()} pc_rejected=$blocked")
    }
    @Test fun extensionsCaseNfdWhitespaceAndMessageJoin() {
        val sources=listOf("ACCESS_TOKEN = fixture-value", "Cookie: fixture=value", "Set-Cookie: fixture=value",
            "eyJmaXh0dXJl.eyJ0ZXN0.signature", "OTP: 12-34-56", "PIN = 1234", "Mã xác thực là 123456",
            "fixture@example.invalid", "Thử@ví-dụ.invalid", "Số thẻ: 4111111111111112", "4111 1111 1111 1111")
        var checked=0
        for(source in sources) for(s in listOf(source,source.uppercase(),Normalizer.normalize(source,Normalizer.Form.NFD))) {
            val r=SummarySourceFilter.inspect(s); invariant("extension_$checked",r)
            assertFalse("extension_$checked",r.canSend); assertNull(r.sendableText);checked++
        }
        for(sep in listOf("\t","\n","\u0085","\u00a0","\u2003","\u2028","\u3000")) {
            val r=SummarySourceFilter.inspect("MẬT${sep}KHẨU${sep}:${sep}fixture")
            invariant("whitespace",r);assertFalse(r.canSend)
        }
        for(parts in listOf(listOf("mật khẩu", "= fixture"),listOf("API_KEY", "is fixture"),listOf("OTP:", "123456"))) {
            val r=SummarySourceFilter.inspectMessages(parts);invariant("join",r);assertFalse(r.canSend)
        }
        println("QA_M2_EXT variants=$checked whitespace=7 joins=3")
    }
    @Test fun lengthInvalidUnicodeAndSafeControls() {
        for(s in listOf("🌱".repeat(12000),"1 ".repeat(6000),"Đã sửa lỗi; kiểm thử tiếp.","OTP hết hạn sau 30 giây", "Mã đơn 123456")) {
            val r=SummarySourceFilter.inspect(s);invariant("safe",r);assertTrue(r.canSend)
        }
        for(s in listOf<String?>(null,"🌱".repeat(12001),"x".repeat(1000000),"a\u0000b","\uD800","\uDC00","a\rb")) {
            val r=SummarySourceFilter.inspect(s);invariant("invalid",r);assertFalse(r.canSend);assertEquals(SummarySourceFilter.MASK,r.redactedText)
        }
        assertFalse(SummarySourceFilter.inspectMessages(List(41){""}).canSend)
        assertTrue(SummarySourceFilter.inspectMessages(listOf("🌱".repeat(11999),"")).canSend)
        assertFalse(SummarySourceFilter.inspectMessages(listOf("🌱".repeat(12000),"")).canSend)
    }
    @Test(timeout=15000) fun worstShapeWithinLimitDoesNotThrowOrEcho() {
        val shapes=listOf("<".repeat(12000),"\n".repeat(11999)+"x", "OTP"+" ".repeat(11996)+"x",
            "@".repeat(12000),"1 ".repeat(6000),"a@".repeat(6000),"🌱".repeat(12000))
        for((i,s) in shapes.withIndex()) {
            val start=System.nanoTime(); val r=SummarySourceFilter.inspect(s);invariant("shape_$i",r)
            println("QA_M2_SHAPE id=$i cp=${s.codePointCount(0,s.length)} elapsed_ms=${(System.nanoTime()-start)/1000000.0}")
        }
    }
}
