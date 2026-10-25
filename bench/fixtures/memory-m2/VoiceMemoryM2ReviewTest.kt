package vn.live.assistant.brain.memory

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import java.io.File
import java.text.Normalizer
import java.util.Locale
import org.junit.Assert.*
import org.junit.Test

/** Chỉ fixture reviewer; gọi filter production, không chép lại regex. */
class VoiceMemoryM2ReviewTest {
    private fun doc(name: String): JsonObject = javaClass.classLoader!!
        .getResourceAsStream("brain/$name")!!.bufferedReader().use {
            JsonParser.parseString(it.readText()).asJsonObject
        }
    private fun own() = doc("voice-memory-m2.json")
    private fun blocked(id: String, text: String) {
        val result = SummarySourceFilter.inspect(text)
        assertFalse(id, result.canSend)
        assertNull(id, result.sendableText)
        assertEquals(id, SummarySourceFilter.MASK, result.redactedText)
        assertFalse(id, result.reasons.isEmpty())
        assertFalse(id, result.toString().contains("VN_FIXTURE_ONLY"))
        assertFalse(id, result.toString().contains("000000000001"))
    }
    @Test fun poAllIdsHaveIndependentBlockAssertions() {
        val rows = doc("memory-source-v2.json")["cases"].asJsonArray
            .map { it.asJsonObject }.filter { it["name"].asString.startsWith("PO_") }
        val ids = rows.map { it["name"].asString.removePrefix("PO_").substringBefore('_') }.toSet()
        assertEquals((1..16).map { "V%02d".format(it) }.toSet() +
            (1..5).map { "C%02d".format(it) }.toSet(), ids)
        assertEquals(30, rows.size)
        for (row in rows) {
            val s = row["input"].asString
            for (value in listOf(s, s.uppercase(Locale.ROOT), Normalizer.normalize(s, Normalizer.Form.NFD))) {
                blocked(row["name"].asString, value)
            }
        }
    }
    @Test fun independentLabelValueAndDiacriticVariantsBlockWholeSource() {
        val rows = own()["blocked"].asJsonArray
        assertEquals(20, rows.size())
        for (row in rows.map { it.asJsonObject }) {
            val s = row["text"].asString
            for (value in listOf(s, s.uppercase(Locale.ROOT), Normalizer.normalize(s, Normalizer.Form.NFD),
                s.split(Regex("\\s+")).joinToString("\n"))) blocked(row["id"].asString, value)
        }
    }
    @Test fun safeTextIsNeverAccentFoldedOrBlanketBlocked() {
        val rows = own()["safe"].asJsonArray
        assertEquals(14, rows.size())
        for (row in rows.map { it.asJsonObject }) {
            val s = row["text"].asString
            for (value in listOf(s, s.uppercase(Locale.ROOT), Normalizer.normalize(s, Normalizer.Form.NFD))) {
                val result = SummarySourceFilter.inspect(value)
                assertTrue(row["id"].asString, result.canSend)
                assertEquals(Normalizer.normalize(value, Normalizer.Form.NFC).trim {
                    it.isWhitespace() || it == '\u0085'
                }, result.sendableText)
                assertTrue(result.reasons.isEmpty())
            }
        }
    }
    @Test fun splittingAtEveryWhitespaceBoundaryStillBlocks() {
        val rows = doc("memory-source-v2.json")["cases"].asJsonArray.map { it.asJsonObject }
            .filter { it["name"].asString.startsWith("PO_") }
        var count = 0
        for (row in rows) {
            val source = row["input"].asString
            for (at in source.indices.filter { source[it].isWhitespace() }) {
                val result = SummarySourceFilter.inspectMessages(listOf(source.substring(0, at), source.substring(at + 1)))
                assertFalse(row["name"].asString, result.canSend)
                assertNull(result.sendableText)
                assertEquals(SummarySourceFilter.MASK, result.redactedText)
                count++
            }
        }
        assertTrue(count > 60)
    }
    @Test fun resultReasonsCannotBeClearedToOpenGate() {
        val result = SummarySourceFilter.inspect("CCCD: 000000000001")
        try {
            @Suppress("UNCHECKED_CAST")
            (result.reasons as MutableSet<SummaryBlockReason>).clear()
            fail("reasons phải bất biến")
        } catch (_: UnsupportedOperationException) { }
        assertFalse(result.canSend)
        assertNull(result.sendableText)
    }
    @Test fun measureEvasionsWithoutTreatingAllowAsApproval() {
        val rows = own()["evasions"].asJsonArray.map { it.asJsonObject }
        assertEquals(5, rows.size)
        val measured = rows.map { row ->
            val result = SummarySourceFilter.inspect(row["text"].asString)
            mapOf("id" to row["id"].asString, "can_send" to result.canSend,
                "sendable_present" to (result.sendableText != null),
                "whole_mask" to (result.redactedText == SummarySourceFilter.MASK),
                "reasons" to result.reasons.map { it.name }.sorted())
        }
        val out = File(System.getenv("VOICE_M2_EVIDENCE"), "kotlin-evasions.json")
        out.writeText(Gson().toJson(measured) + "\n")
    }
    @Test fun supplementaryCombiningMarkMustMatchPythonFoldPolicy() {
        // U+1D165 MUSICAL SYMBOL COMBINING STEM: category Mc, UTF-16 gồm hai Char.
        blocked("E05", "ma\uD834\uDD65t khau la VN_FIXTURE_ONLY")
    }
}
