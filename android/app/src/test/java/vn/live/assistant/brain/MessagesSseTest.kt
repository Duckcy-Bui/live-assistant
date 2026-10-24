package vn.live.assistant.brain

import org.junit.Assert.*
import org.junit.Test

class MessagesSseTest {
    @Test fun utf8SplitEveryByteAndThinkingIgnoredAndUsageNotAddedTwice() {
        val thinking = "data: {\"type\":\"content_block_delta\",\"delta\":{\"type\":\"thinking_delta\",\"thinking\":\"ẩn\"}}\r\n\r\n"
        val stream = (START + thinking + textDelta("Mẫu 🐈 3 lượt.") + END.replace("data: {\"type\":\"message_stop\"}",
            "data: {\"type\":\"message_delta\",\"usage\":{\"output_tokens\":6}}\n\ndata: {\"type\":\"message_stop\"}")).toByteArray()
        for (size in listOf(1, 2, 3, 7, stream.size)) {
            val text = StringBuilder(); val parser = MessagesSse({ text.append(it) })
            stream.toList().chunked(size).forEach { parser.feed(it.toByteArray()) }
            assertNull(parser.endOfInput()); assertEquals("Mẫu 🐈 3 lượt.", text.toString())
            assertEquals(TokenUsage(200, 6, 5, 7), parser.usage)
            assertEquals("Mẫu 🐈 3 lượt.".toByteArray().size.toLong(), parser.outputBytes)
        }
    }
    @Test fun invalidDataDoesNotEscapeOrTreatBooleanAsUsage() {
        val bad = listOf("data: nope\n\n", "data: {\"type\":\"message_start\",\"message\":{\"usage\":{\"input_tokens\":true}}}\n\n",
            "data: {\"type\":\"message_delta\",\"type\":\"message_stop\"}\n\n", "data: {}\n\n")
        for (b in bad) {
            val parser = MessagesSse({ fail("must not emit") })
            parser.feed(b.toByteArray()); parser.feed(END.toByteArray())
            assertEquals("invalid_sse", parser.endOfInput())
        }
    }
    @Test fun missingMessageStopAndOversizedAndBadUtf8FailClosed() {
        val p = MessagesSse({}); p.feed(START.toByteArray()); assertEquals("truncated_stream", p.endOfInput())
        val huge = MessagesSse({}, 16); huge.feed("data: ${"x".repeat(20)}\n\n".toByteArray()); assertEquals("invalid_sse", huge.error)
        val invalid = MessagesSse({}); invalid.feed(byteArrayOf(-61, 10)); assertEquals("invalid_sse", invalid.error)
    }
    @Test fun multiLineCommentAndStopNeedsPhysicalEofFromCaller() {
        val p = MessagesSse({})
        p.feed(": heartbeat\n\ndata: {\"type\":\n".toByteArray())
        p.feed("data: \"message_stop\"}\n\n".toByteArray())
        assertTrue(p.messageStopped); assertNull(p.endOfInput())
    }
    @Test fun invalidEscapedSurrogatesCannotBecomeReplacementText() {
        val parser = MessagesSse({ fail("invalid unicode must not emit") })
        parser.feed("data: {\"type\":\"content_block_delta\",\"delta\":{\"type\":\"text_delta\",\"text\":\"\\ud800\"}}\n\n".toByteArray())
        assertEquals("invalid_sse", parser.error)
        assertThrows(IllegalArgumentException::class.java) { StreamJson.encode("\uD800") }
    }
    @Test fun codecEscapesAndRejectsTrailingDuplicateAndWrongNumbers() {
        val raw = mapOf("s" to "\n\r\t\\\"🐈", "b" to true, "x" to listOf(1, null))
        val encoded = StreamJson.encode(raw)
        val decoded = StreamJson.parse(encoded) as Map<*, *>
        assertEquals(raw["s"], decoded["s"])
        for (s in listOf("{}{}", "{\"a\":1,\"a\":2}", "01", "1.", "{\"a\":NaN}"))
            assertThrows(IllegalArgumentException::class.java) { StreamJson.parse(s) }
    }
}
