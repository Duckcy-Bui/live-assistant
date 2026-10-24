package vn.live.assistant.giong

// A3 (L-58, la-voice): làm sạch chữ trước khi đọc, phần CƠ BẢN của server/voice/textnorm.py for_tts: bỏ khối code,
// bỏ dấu `code`, [chữ](link) → chữ, URL → tên miền, bỏ dấu đầu dòng markdown (#, >, -, *, +, "1."), bỏ ** __ * ~~,
// bỏ ngoặc kép, gộp khoảng trắng. KHÔNG port phần đọc số/đơn vị/đường dẫn/phím tắt: Google TTS tự đọc số; nếu nghe thử
// thấy cần thì port thêm có kiểm chéo như CatCau.

private val CODE_BLOCK = Regex("```.*?(```|$)", RegexOption.DOT_MATCHES_ALL)
private val INLINE_CODE = Regex("`([^`]*)`")
private val LINK = Regex("\\[([^\\]]+)\\]\\((?:[^)]*)\\)")
private val URL = Regex("\\bhttps?://(?:www\\.)?([^/\\s)\"“”'<>`]+)[^\\s)\"“”'<>`]*")
private val LINE_MARK = Regex("^\\s*(?:#{1,6}\\s+|>\\s*|[-*+]\\s+|\\d+[.)]\\s+)", RegexOption.MULTILINE)
private val EMPH = Regex("(\\*\\*|__|\\*|~~)")
private val QUOTES = Regex("[\"“”„«»]")
private val SPACES = Regex("\\s+")

fun lamSachDeDoc(s: String): String {
    var t = CODE_BLOCK.replace(s, " ")
    t = INLINE_CODE.replace(t) { it.groupValues[1] }
    t = LINK.replace(t) { it.groupValues[1] }
    t = URL.replace(t) { it.groupValues[1] }
    t = LINE_MARK.replace(t, "")
    t = EMPH.replace(t, "")
    t = QUOTES.replace(t, "")
    t = SPACES.replace(t, " ").trim()
    return if (t.any { it.isLetterOrDigit() }) t else ""
}
