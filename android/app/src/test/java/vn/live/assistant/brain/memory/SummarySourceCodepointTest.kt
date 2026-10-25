package vn.live.assistant.brain.memory

import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.*
import org.junit.Test

class SummarySourceCodepointTest {
    private fun rows() = javaClass.classLoader!!.getResourceAsStream("brain/memory-source-codepoints.json")!!
        .bufferedReader().use { JsonParser.parseString(it.readText()).asJsonObject["cases"].asJsonArray }
        .map { it.asJsonObject }
    private fun check(e: JsonObject, r: SummarySourceCheck) {
        assertEquals(e["can_send"].asBoolean, r.canSend)
        assertEquals(e["redacted"].asString, r.redactedText)
        assertEquals(e["reasons"].asJsonArray.map { it.asString }.toSet(), r.reasons.map { it.name }.toSet())
        assertEquals(if(e["sendable"].isJsonNull) null else e["sendable"].asString, r.sendableText)
    }
    @Test fun sourceMarksMatchPythonCodepoints() {
        val rows=rows(); assertEquals(18, rows.size)
        for(row in rows) check(row["expected"].asJsonObject, SummarySourceFilter.inspect(row["input"].asString))
    }
    @Test fun splitMessagesMarksStillBlock() {
        val rows=rows().filter { it.has("parts") }; assertEquals(15, rows.size)
        for(row in rows) check(row["messages_expected"].asJsonObject,
            SummarySourceFilter.inspectMessages(row["parts"].asJsonArray.map { it.asString }))
    }
    @Test fun supplementaryCharactersStayIntactInSafeOutput() {
        val s="Đã xem 😀 𝄞 𐀀; không có thông tin riêng."
        val r=SummarySourceFilter.inspect(s)
        assertTrue(r.canSend); assertEquals(s,r.sendableText); assertEquals(s,r.redactedText)
    }
    @Test fun marksHaveThePinnedUnicodeCategories() {
        assertEquals(Character.NON_SPACING_MARK.toInt(),Character.getType(0x101FD))
        assertEquals(Character.COMBINING_SPACING_MARK.toInt(),Character.getType(0x1D165))
        assertEquals(Character.ENCLOSING_MARK.toInt(),Character.getType(0x20DD))
    }
}
