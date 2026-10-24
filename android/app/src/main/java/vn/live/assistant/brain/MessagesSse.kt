package vn.live.assistant.brain

import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.charset.CodingErrorAction

/** Parser tăng dần theo byte. Lỗi chỉ đặt cờ; caller vẫn đọc nốt HTTP tới EOF. */
class MessagesSse(private val onText: (String) -> Unit, private val maxEventBytes: Int = 1_000_000) {
    var usage: TokenUsage? = null
        private set
    var usageSource: String? = null
        private set
    var outputBytes = 0L
        private set
    var bytesAtUsage = 0L
        private set
    var messageStopped = false
        private set
    var error: String? = null
        private set
    private val rawUsage = mutableMapOf<String, Any?>()
    private val line = ByteArrayOutputStream()
    private val data = StringBuilder()
    private var eventBytes = 0
    private val utf8 = Charsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
        .onUnmappableCharacter(CodingErrorAction.REPORT)

    fun feed(bytes: ByteArray, count: Int = bytes.size) {
        require(count in 0..bytes.size)
        if (error != null || messageStopped) return
        try {
            for (i in 0 until count) {
                if (bytes[i] == 10.toByte()) {
                    val decoded = utf8.reset().decode(ByteBuffer.wrap(line.toByteArray())).toString().removeSuffix("\r")
                    line.reset(); onLine(decoded)
                    if (error != null || messageStopped) return
                } else {
                    require(line.size() < maxEventBytes)
                    line.write(bytes[i].toInt())
                }
            }
        } catch (_: Exception) { fail("invalid_sse") }
    }
    private fun fail(reason: String) { error = reason; line.reset(); data.setLength(0) }
    private fun onLine(value: String) {
        if (value.startsWith("data:")) {
            val part = value.substring(5).removePrefix(" ")
            eventBytes += part.toByteArray(Charsets.UTF_8).size + 1
            require(eventBytes <= maxEventBytes)
            if (data.isNotEmpty()) data.append('\n')
            data.append(part)
        } else if (value.isEmpty() && data.isNotEmpty()) {
            val event = StreamJson.parse(data.toString()) as? Map<*, *> ?: throw IllegalArgumentException("event")
            data.setLength(0); eventBytes = 0
            val kind = event["type"] as? String ?: throw IllegalArgumentException("event_type")
            if (kind == "error" || event.containsKey("error")) { fail("upstream_error"); return }
            when (kind) {
                "message_start" -> {
                    val message = event["message"] as? Map<*, *> ?: throw IllegalArgumentException("message")
                    addUsage(message["usage"] ?: emptyMap<String, Any?>(), kind)
                }
                "message_delta" -> addUsage(event["usage"] ?: emptyMap<String, Any?>(), kind)
                "content_block_delta" -> {
                    val delta = event["delta"] as? Map<*, *> ?: throw IllegalArgumentException("delta")
                    if (delta["type"] == "text_delta") {
                        val text = delta["text"] as? String ?: throw IllegalArgumentException("text")
                        if (text.isNotEmpty()) { outputBytes += text.toByteArray(Charsets.UTF_8).size; onText(text) }
                    }
                }
                "message_stop" -> messageStopped = true // Chưa phải EOF vật lý.
            }
        }
    }
    private fun addUsage(value: Any?, source: String) {
        val u = value as? Map<*, *> ?: throw IllegalArgumentException("usage")
        for (key in listOf("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) {
            if (u.containsKey(key)) rawUsage[key] = u[key]
        }
        fun count(key: String): Long {
            if (!rawUsage.containsKey(key)) return 0
            val n = rawUsage[key] as? StreamJson.Number ?: throw IllegalArgumentException("usage_type")
            require(Regex("[0-9]+").matches(n.raw))
            return n.raw.toLong().also { require(it >= 0) }
        }
        if (rawUsage.containsKey("input_tokens")) {
            usage = TokenUsage(count("input_tokens"), count("output_tokens"),
                count("cache_read_input_tokens"), count("cache_creation_input_tokens"))
            // Event thiếu output_tokens không phải chứng cứ cho đầu ra mới.
            if (u.containsKey("output_tokens")) {
                usageSource = source; bytesAtUsage = outputBytes
            }
        }
    }
    /** Không coi EOF thay message_stop hay tự nhận event thiếu dòng trống. */
    fun endOfInput(): String? = error ?: if (!messageStopped) "truncated_stream" else null
}
