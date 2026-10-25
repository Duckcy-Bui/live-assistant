package vn.live.assistant.brain.memory

import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test

class SummarySourceEvasionTest {
    private fun doc() = javaClass.classLoader!!.getResourceAsStream("brain/memory-source-v3.json")!!
        .bufferedReader().use { JsonParser.parseString(it.readText()).asJsonObject }
    private fun check(row: JsonObject, actual: SummarySourceCheck) {
        val e=row["expected"].asJsonObject
        assertEquals(row["name"].asString,e["can_send"].asBoolean,actual.canSend)
        assertEquals(e["redacted"].asString,actual.redactedText)
        assertEquals(e["reasons"].asJsonArray.map { it.asString }.toSet(),actual.reasons.map { it.name }.toSet())
        assertEquals(if(e["sendable"].isJsonNull) null else e["sendable"].asString,actual.sendableText)
        if(!row["pc"].asJsonObject["allowed"].asBoolean) assertFalse(actual.canSend)
    }
    @Test fun allSourcesAndPcGateMatchV3() {
        val rows=doc()["cases"].asJsonArray;assertEquals(139,rows.size())
        for(r in rows) {val row=r.asJsonObject
            check(row,SummarySourceFilter.inspect(if(row["input"].isJsonNull) null else row["input"].asString))}
    }
    @Test fun messagesMatchIncludingLiteralAndRealLineBreaks() {
        val rows=doc()["messages"].asJsonArray;assertEquals(23,rows.size())
        for(r in rows) {val row=r.asJsonObject
            check(row,SummarySourceFilter.inspectMessages(row["parts"].asJsonArray.map { it.asString }))}
    }
    @Test fun longLabelGapIsBlockedButOtherLinesArePreserved() {
        assertFalse(SummarySourceFilter.inspect("mật kh"+"\n".repeat(10000)+"ẩu là VN_FIXTURE_ONLY").canSend)
        val s="khác\nẩu là tài liệu";assertEquals(s,SummarySourceFilter.inspect(s).sendableText)
    }
}
