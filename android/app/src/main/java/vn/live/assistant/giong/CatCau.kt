package vn.live.assistant.giong

// A3 (L-58, la-voice): port 1:1 của server/voice/textnorm.py SentenceSplitter (bản máy tính, gồm T4.59, T5.72, T5.77;
// any_comma = false như cấu hình đang dùng). Nhận chữ theo dòng chảy, trả các đoạn đã trọn để đọc ngay. Kiểm chéo bằng
// mẫu sinh từ chính bản Python (android/tools/sinh_mau_cat_cau.py → test/resources/cat-cau-mau.txt).
// Lưu ý: Kotlin đếm độ dài theo UTF-16; chữ Việt đều 1 đơn vị nên giống Python, emoji thì có thể lệch.

const val CAP_COMMA_MIN = 15
const val LONG_TOKEN = 20
private const val END = ".!?…;"
private const val CLOSERS = "\"')]}”’»"
private val ABBR_KEEP = setOf("tp", "ts", "ths", "pgs", "gs", "bs", "ks", "mr", "mrs", "dr")
private val ABBR_SOFT = setOf("v.v", "vd", "etc", "e.g", "i.e")
private val LABELS = setOf("bước", "mục", "phần", "câu", "điều", "ý", "bài", "chương", "step", "option")

/** Python str.rfind(sub, 0, end): vị trí cuối cùng của `c` có chỉ số < end, -1 nếu không có. */
private fun String.rfindBefore(c: Char, end: Int): Int = if (end <= 0) -1 else lastIndexOf(c, minOf(end, length) - 1)

private fun String.pyStrip(): String = trim { it.isWhitespace() }
private fun String.coChu(): Boolean = any { it.isLetterOrDigit() || it == '_' }
/** Python str.split(): tách theo mọi khoảng trắng Unicode (Regex \\s của Java mặc định chỉ ASCII). */
private fun String.pySplit(): List<String> {
    val out = mutableListOf<String>()
    val sb = StringBuilder()
    for (c in this) {
        if (c.isWhitespace()) { if (sb.isNotEmpty()) { out += sb.toString(); sb.clear() } } else sb.append(c)
    }
    if (sb.isNotEmpty()) out += sb.toString()
    return out
}

/** T5.72: khoảng trắng cuối cùng trước `end`, nhưng không cắt trong vòng hai từ ngay sau một số. */
internal fun spaceBefore(text: String, end: Int): Int {
    val k = text.rfindBefore(' ', end)
    var j = k
    while (j > 0) {
        val w = text.substring(0, j).pySplit()
        if (w.takeLast(2).none { it.last().isDigit() }) break
        j = text.rfindBefore(' ', j)
    }
    return if (j > 0) j else k
}

/** Dấu chấm ở b[i] (theo sau là khoảng trắng): "keep" = không cắt, "soft" = cắt chỉ khi chữ sau viết hoa, null = thường. */
internal fun dotKind(b: String, i: Int): String? {
    val start = maxOf(b.rfindBefore(' ', i), b.rfindBefore('\n', i)) + 1
    val tok = b.substring(start, i).trimStart('(')
    val low = tok.lowercase()
    if (low in ABBR_KEEP) return "keep"
    if (low in ABBR_SOFT) return "soft"
    if (tok.isNotEmpty() && tok.all { it.isDigit() } && tok.length <= 3) {
        val before = b.substring(0, start).trimEnd(' ')
        if (before.isEmpty() || before.endsWith("\n")) return "keep"
        val label = before.pySplit().last()
        val head = before.substring(0, before.length - label.length).trimEnd(' ')
        if (label.lowercase() in LABELS && (head.isEmpty() || head.endsWith("\n") || head.last() in END)) return "keep"
    }
    return null
}

class CatCau(
    private val firstMin: Int = 25,
    private val maxChars: Int = 200,
    private val firstMax: Int? = 60,
) {
    private var buf = ""
    var daTra = 0
        private set
    /** Lý do của chỗ cắt vừa trả (giống CUT_REASONS của Python), để đo. */
    var lyDo: String? = null
        private set

    fun feed(delta: String): List<String> {
        buf += delta
        val out = mutableListOf<String>()
        while (true) {
            val cut = findCut() ?: break
            out += take(cut)
        }
        return out
    }

    fun flush(): List<String> {
        val rest = buf
        buf = ""
        lyDo = "flush"
        return clean(rest)
    }

    private fun cut(at: Int?, why: String): Int? { lyDo = why; return at }

    private fun findCut(): Int? {
        val natural = naturalCut()
        val lim = firstMax
        if (daTra == 0 && lim != null && lim > 0 &&
            (natural == null && buf.length > lim || natural != null && natural > lim)) {
            val head = buf.substring(0, minOf(lim + 1, buf.length))
            var k = head.lastIndexOf(", ")
            if (k >= 0 && head.substring(0, k).pyStrip().length >= CAP_COMMA_MIN) return cut(k + 1, "cap_comma")
            val hard = 2 * lim
            if (natural != null && natural <= hard || natural == null && buf.length <= hard) return natural
            k = buf.indexOf(", ", lim)
            if (k >= 0 && k + 2 <= hard) return cut(k + 1, "overlong_comma")
            val s0 = buf.rfindBefore(' ', lim) + 1
            val e0 = buf.indexOf(' ', lim)
            if (buf.substring(0, s0).pyStrip().length < CAP_COMMA_MIN && (e0 < 0 || e0 - s0 >= LONG_TOKEN)) {
                return if (e0 > 0) cut(e0, "hard_after_token") else null
            }
            k = spaceBefore(head, head.length)
            return if (k > 0) cut(k, "hard_space") else cut(lim, "hard_limit")
        }
        return natural
    }

    private fun naturalCut(): Int? {
        val b = buf
        var i = 0
        loop@ while (i < b.length) {
            val ch = b[i]
            if (ch == '\n') return cut(i + 1, "newline")
            if (ch in END) {
                var j = i + 1
                while (j < b.length && (b[j] in END || b[j] in CLOSERS)) j++
                if (j < b.length && b[j].isWhitespace()) {
                    val kind = if (ch == '.' && j == i + 1) dotKind(b, i) else null
                    if (kind == "keep") { i++; continue@loop }
                    if (kind == "soft") {
                        var k = j
                        while (k < b.length && b[k] == ' ') k++
                        if (k >= b.length) return null
                        if (b[k] != '\n' && !b[k].isUpperCase()) { i++; continue@loop }
                    }
                    return cut(j, "end_punct")
                }
                if (j >= b.length) return null
            }
            i++
        }
        if (daTra == 0) {
            // Python re ',\s' (chỉ dấu phẩy ĐẦU TIÊN có khoảng trắng theo sau, any_comma = false)
            val k = (0 until b.length - 1).firstOrNull { b[it] == ',' && b[it + 1].isWhitespace() }
            if (k != null && b.substring(0, k).pyStrip().length >= firstMin) return cut(k + 2, "first_comma")
        }
        if (b.length > maxChars) {
            val head = b.substring(0, maxChars)
            val k = head.lastIndexOf(", ")
            if (k > 0) return cut(k + 1, "max_chars_comma")
            val s = spaceBefore(head, head.length)
            return if (s > 0) cut(s, "max_chars_space") else cut(maxChars, "max_chars_limit")
        }
        return null
    }

    private fun take(at: Int): List<String> {
        val piece = buf.substring(0, at)
        buf = buf.substring(at)
        return clean(piece)
    }

    private fun clean(piece: String): List<String> {
        val s = piece.pyStrip()
        if (!s.coChu()) return emptyList()
        daTra++
        return listOf(s)
    }
}
