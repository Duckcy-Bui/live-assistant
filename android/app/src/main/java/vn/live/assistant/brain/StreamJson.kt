package vn.live.assistant.brain

/** Codec nhỏ cho Messages, không dependency/runtime log. Giữ số dạng raw để bác token 1.0/bool. */
internal object StreamJson {
    data class Number(val raw: String)
    fun encode(value: Any?): String = when (value) {
        null -> "null"
        is String -> buildString {
            requireUnicode(value)
            append('"')
            for (c in value) when (c) {
                '"' -> append("\\\""); '\\' -> append("\\\\"); '\b' -> append("\\b")
                '\u000C' -> append("\\f"); '\n' -> append("\\n"); '\r' -> append("\\r"); '\t' -> append("\\t")
                else -> if (c < ' ') append("\\u%04x".format(c.code)) else append(c)
            }
            append('"')
        }
        is Boolean, is Int, is Long -> value.toString()
        is Map<*, *> -> value.entries.joinToString(",", "{", "}") {
            require(it.key is String); encode(it.key) + ":" + encode(it.value)
        }
        is List<*> -> value.joinToString(",", "[", "]") { encode(it) }
        else -> throw IllegalArgumentException("invalid_json_value")
    }
    private fun requireUnicode(value: String) {
        var i = 0
        while (i < value.length) {
            val c = value[i++]
            if (c.isHighSurrogate()) { require(i < value.length && value[i].isLowSurrogate()); i++ }
            else require(!c.isLowSurrogate())
        }
    }
    fun parse(text: String): Any? = Parser(text).run { value(0).also { space(); require(at == text.length) } }
    private class Parser(val text: String) {
        var at = 0
        fun space() { while (at < text.length && text[at] in " \t\r\n") at++ }
        fun value(depth: Int): Any? {
            require(depth <= 64); space(); require(at < text.length)
            return when (text[at]) {
                '{' -> {
                    at++; space(); val map = linkedMapOf<String, Any?>()
                    if (take('}')) map else {
                        do {
                            space(); require(at < text.length && text[at] == '"'); val key = string()
                            require(!map.containsKey(key)); space(); require(take(':'))
                            map[key] = value(depth + 1); space()
                        } while (take(','))
                        require(take('}')); map
                    }
                }
                '[' -> {
                    at++; space(); val list = mutableListOf<Any?>()
                    if (take(']')) list else {
                        do { list += value(depth + 1); space() } while (take(','))
                        require(take(']')); list
                    }
                }
                '"' -> string()
                't' -> { literal("true"); true }
                'f' -> { literal("false"); false }
                'n' -> { literal("null"); null }
                else -> {
                    val start = at
                    while (at < text.length && text[at] in "-+0123456789.eE") at++
                    val raw = text.substring(start, at)
                    require(raw.length <= 128 && Regex("-?(0|[1-9][0-9]*)(\\.[0-9]+)?([eE][+-]?[0-9]+)?").matches(raw))
                    Number(raw)
                }
            }
        }
        private fun literal(s: String) { require(text.startsWith(s, at)); at += s.length }
        private fun take(c: Char): Boolean = (at < text.length && text[at] == c).also { if (it) at++ }
        private fun string(): String {
            require(take('"')); val out = StringBuilder()
            while (at < text.length) {
                val c = text[at++]
                if (c == '"') return out.toString().also { requireUnicode(it) }
                require(c >= ' ')
                if (c != '\\') { out.append(c); continue }
                require(at < text.length)
                when (val escape = text[at++]) {
                    '"', '\\', '/' -> out.append(escape)
                    'b' -> out.append('\b'); 'f' -> out.append('\u000C'); 'n' -> out.append('\n')
                    'r' -> out.append('\r'); 't' -> out.append('\t')
                    'u' -> { require(at + 4 <= text.length)
                        val hex = text.substring(at, at + 4); require(hex.all { it in "0123456789abcdefABCDEF" })
                        out.append(hex.toInt(16).toChar()); at += 4 }
                    else -> throw IllegalArgumentException("invalid_json")
                }
            }
            throw IllegalArgumentException("invalid_json")
        }
    }
}
