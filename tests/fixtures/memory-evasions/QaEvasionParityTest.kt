package vn.live.assistant.brain.memory

import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test

class QaEvasionParityTest {
    @Test fun actualPcBlocksAlsoBlockKotlinWithNullAndFullMask() {
        val raw=javaClass.classLoader!!.getResourceAsStream("brain/qa-evasion-pc.json")!!.bufferedReader().use{it.readText()}
        val rows=JsonParser.parseString(raw).asJsonObject["cases"].asJsonArray
        assertEquals(120,rows.size())
        for(row in rows) {
            val item=row.asJsonObject;val id=item["id"].asString
            assertTrue(item["pc_blocked"].asBoolean)
            val got=SummarySourceFilter.inspect(item["input"].asString)
            assertFalse(id,got.canSend);assertNull(id,got.sendableText)
            assertEquals(id,SummarySourceFilter.MASK,got.redactedText)
        }
    }
    @Test(timeout=15000) fun boundedLongGapsAndSafeViews() {
        val text="mật kh"+"\n".repeat(11970)+"ẩu là VN_FIXTURE_ONLY"
        assertTrue(text.codePointCount(0,text.length)<=12000)
        val r=SummarySourceFilter.inspect(text)
        assertFalse(r.canSend);assertNull(r.sendableText);assertEquals(SummarySourceFilter.MASK,r.redactedText)
        for(s in listOf("Số đơn １２３４５６","Chữ\u200b an toàn 🌱.","Đây là\\n trong tài liệu.","Mật khẩu của em cần đổi định kỳ."))
            assertEquals(s,SummarySourceFilter.inspect(s).sendableText)
    }
}
