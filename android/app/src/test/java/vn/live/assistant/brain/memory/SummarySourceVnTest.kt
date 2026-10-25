package vn.live.assistant.brain.memory

import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test

class SummarySourceVnTest {
    private fun vectors(): JsonObject = javaClass.classLoader!!.getResourceAsStream("brain/memory-source-v2.json")!!
        .bufferedReader().use { JsonParser.parseString(it.readText()).asJsonObject }
    private fun equalExpected(row: JsonObject, r: SummarySourceCheck): Boolean {
        val e=row["expected"].asJsonObject
        return e["can_send"].asBoolean==r.canSend && e["redacted"].asString==r.redactedText &&
            e["reasons"].asJsonArray.map{it.asString}.toSet()==r.reasons.map{it.name}.toSet() &&
            (if(e["sendable"].isJsonNull) null else e["sendable"].asString)==r.sendableText
    }
    @Test fun poV01ToV16AndC01ToC05() {
        val rows=vectors()["cases"].asJsonArray.map{it.asJsonObject}.filter{it["name"].asString.startsWith("PO_")}
        assertEquals(30,rows.size)
        val bad=rows.filterNot { equalExpected(it,SummarySourceFilter.inspect(it["input"].asString)) }.map{it["name"].asString}
        assertEquals(emptyList<String>(),bad)
    }
    @Test fun everyPoSourceSplitAcrossMessagesStillBlockedWithoutValueLeak() {
        val rows=vectors()["messages"].asJsonArray.map{it.asJsonObject}
        assertEquals(30,rows.size)
        val bad=rows.filterNot { equalExpected(it,SummarySourceFilter.inspectMessages(it["parts"].asJsonArray.map{v->v.asString})) }.map{it["name"].asString}
        assertEquals(emptyList<String>(),bad)
    }
    @Test fun poVariantsNfdAndUppercaseUseDetectionViewOnly() {
        val rows=vectors()["cases"].asJsonArray.map{it.asJsonObject}.filter{it["name"].asString.startsWith("PO_")}
        for(row in rows) for(s in listOf(row["input"].asString.uppercase(java.util.Locale.ROOT),
            java.text.Normalizer.normalize(row["input"].asString,java.text.Normalizer.Form.NFD))) {
            val r=SummarySourceFilter.inspect(s)
            assertFalse(row["name"].asString,r.canSend);assertNull(r.sendableText)
            assertEquals(row["name"].asString,SummarySourceFilter.MASK,r.redactedText)
        }
    }
    @Test fun noBlanketBlockingNumbersOrPolicyDiscussion() {
        for(row in vectors()["cases"].asJsonArray.map{it.asJsonObject}.filter{it["name"].asString.startsWith("N0")}) {
            val s=row["input"].asString;val result=SummarySourceFilter.inspect(s)
            assertTrue(row["name"].asString,result.canSend)
            assertEquals(row["name"].asString,s,result.sendableText)
        }
    }
    @Test fun allNewVectorsAndPcGateRemainConsistent() {
        val rows=vectors()["cases"].asJsonArray.map{it.asJsonObject}
        assertEquals(103,rows.size)
        for(row in rows) {
            val s=if(row["input"].isJsonNull) null else row["input"].asString
            val result=SummarySourceFilter.inspect(s)
            assertTrue(row["name"].asString,equalExpected(row,result))
            if(!row["pc"].asJsonObject["allowed"].asBoolean) assertFalse(result.canSend)
        }
    }
    @Test fun detectionViewNeverChangesSafeTextOrEchoesSensitiveSource() {
        val safe="Đã đọc tài liệu căn cước; số đơn 000000000001."
        assertEquals(safe,SummarySourceFilter.inspect(safe).sendableText)
        for(s in listOf("CCCD: 000000000001. OTP: 123456", "mật khẩu của tôi là VN_FIXTURE_ONLY",
            "ma OTP la hai bon sau tam mot khong", "ĐT của mình: +84 90 000 0000")) {
            val r=SummarySourceFilter.inspect(s)
            assertFalse(r.canSend);assertNull(r.sendableText);assertEquals(SummarySourceFilter.MASK,r.redactedText)
            assertFalse(r.toString().contains("000000000001"));assertFalse(r.toString().contains("VN_FIXTURE_ONLY"))
        }
    }
}
