package vn.live.assistant.brain.memory

import java.text.Normalizer
import java.util.regex.Pattern

/** M2 thuần RAM: không có POST/UI/log. Phát hiện vẫn CHẶN gửi, dù có bản che cục bộ. */
enum class SummaryBlockReason { INVALID_TEXT, TOO_LONG, PC_UNSAFE, CREDENTIAL, OTP, EMAIL, CARD, IDENTITY, BANK_ACCOUNT, PHONE }
class SummarySourceCheck internal constructor(val redactedText: String, reasons: Set<SummaryBlockReason>) {
    val reasons: Set<SummaryBlockReason> = java.util.Collections.unmodifiableSet(reasons.toSet())
    val canSend: Boolean get() = reasons.isEmpty()
    val sendableText: String? get() = if (canSend) redactedText else null
    override fun toString() = "SummarySourceCheck(canSend=$canSend,reasons=$reasons)"
}

object SummarySourceFilter {
    const val MAX_SOURCE_CHARS = 12000 // MemoryPolicy PC; tính Unicode code point.
    const val MAX_SOURCE_MESSAGES = 40
    const val MASK = "[ĐÃ CHE]"
    private data class Span(val start: Int, val end: Int)
    // Cùng tập mẫu cấm safe_text PC; cờ Unicode cho \s/case/boundary trên JVM.
    private val pc = listOf(
        "\\b(?:sk-|AIza|ghp_|github_pat_)[A-Za-z0-9_-]{8,}",
        "(?:api[_ -]?key|password|passwd|secret|authorization|mật\\s*khẩu|khóa\\s*api|khoá\\s*api)\\s*(?:[:=]|\\blà\\b|\\bis\\b)\\s*\\S+",
        "\\bbearer\\s+\\S+", "-----BEGIN [A-Z ]*PRIVATE KEY-----", "data:(?:image|audio)/",
        "[A-Za-z0-9+/=_-]{48,}", "^\\s*(?:user|assistant|system|người dùng|trợ lý)\\s*:", "<[^>]+>", "```")
        .mapIndexed { i, p -> regex(p, ignoreCase = i !in setOf(3, 5, 7, 8)) }
    private val credentials = regex("(?:api[_ -]?key|password|passwd|secret|authorization|mật\\s*khẩu|khóa\\s*api|khoá\\s*api|(?:access|refresh|auth|id)[_ -]?token|token|client[_ -]?secret|session[_ -]?(?:key|token|id))\\s*(?:[:=]|\\blà\\b|\\bis\\b)\\s*[^\\s\\n][^\\n]*")
    private val bearer = regex("\\bbearer\\s+[^\\s\\n][^\\n]*")
    private val cookie = regex("\\b(?:set-cookie|cookie)\\s*:\\s*[^\\s\\n][^\\n]*")
    private val jwt = regex("\\beyJ[A-Za-z0-9_-]{5,}\\.[A-Za-z0-9_-]{4,}\\.[A-Za-z0-9_-]{4,}")
    private val otp = regex("(?:\\botp\\b|\\bpin\\b|mã\\s*(?:otp|pin|xác\\s*thực|xác\\s*minh|dùng\\s*một\\s*lần|bảo\\s*mật))\\s*(?::|=|\\blà\\b|\\bis\\b)?\\s*[0-9](?:[ -]?[0-9]){3,7}(?![ -]?[0-9])")
    private val cardLabel = regex("(?:số\\s*thẻ|card\\s*(?:number|no)|\\bpan)\\s*(?::|=|\\blà\\b|\\bis\\b)?\\s*[0-9][^\\n]*")
    // Bao gồm địa chỉ nội bộ/Unicode. Không phải validator RFC hoặc danh sách mọi PII.
    private val email = regex("[^\\s@<>()\\[\\]{}\"';:,\\\\/]{1,64}@[^\\s@<>()\\[\\]{}\"';:,\\\\/]{1,255}")
    // Chỉ view phát hiện được bỏ dấu; không sửa byte nguồn an toàn hoặc prompt.
    private const val OWN = "(?:\\s+(?:cua\\s+(?:toi|minh|ban)|dang\\s*nhap|ngan\\s*hang)){0,2}"
    private const val SEP = "\\s*(?::|=|\\bla\\b|\\bis\\b)\\s*"
    private const val OPTIONAL = "\\s*(?::|=|\\bla\\b|\\bis\\b)?\\s*"
    private const val OTP_LABEL = "\\b(?:(?:ma\\s*)?(?:otp|pin)|ma\\s*(?:xac\\s*thuc|xac\\s*minh|bao\\s*mat|dung\\s*mot\\s*lan))\\b"
    private const val NUMBER_WORD = "(?:khong|mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin|muoi)\\b"
    private val vn = listOf(
        SummaryBlockReason.CREDENTIAL to regex("\\b(?:mat\\s*khau|khoa\\s*api|api[_ -]?key|token|(?:access|refresh|auth|id)[_ -]?token|client[_ -]?secret)\\b"+OWN+SEP+"\\S"),
        SummaryBlockReason.OTP to regex(OTP_LABEL+OWN+SEP+"\\S"),
        SummaryBlockReason.OTP to regex(OTP_LABEL+OWN+"\\s+(?:[0-9]|"+NUMBER_WORD+")"),
        SummaryBlockReason.IDENTITY to regex("\\b(?:cccd|cmnd|(?:so\\s*)?can\\s*cuoc(?:\\s*cong\\s*dan)?)\\b"+OWN+OPTIONAL+"[0-9]"),
        SummaryBlockReason.BANK_ACCOUNT to regex("\\b(?:stk|so\\s*tai\\s*khoan(?:\\s*ngan\\s*hang)?)\\b"+OWN+OPTIONAL+"[0-9]"),
        SummaryBlockReason.PHONE to regex("\\b(?:sdt|dt|(?:so\\s*)?dien\\s*thoai)\\b"+OWN+OPTIONAL+"\\+?[0-9]")
    )
    private fun detectionView(s: String): String = buildString {
        val nfd = Normalizer.normalize(s, Normalizer.Form.NFD)
        var offset = 0
        while (offset < nfd.length) {
            val cp = nfd.codePointAt(offset)
            offset += Character.charCount(cp)
            when(Character.getType(cp)) {
                Character.NON_SPACING_MARK.toInt(), Character.COMBINING_SPACING_MARK.toInt(),
                Character.ENCLOSING_MARK.toInt() -> Unit
                else -> appendCodePoint(when(cp) { 'đ'.code -> 'd'.code; 'Đ'.code -> 'D'.code; else -> cp })
            }
        }
    }.lowercase(java.util.Locale.ROOT)
    private fun regex(p: String, ignoreCase: Boolean = true): Pattern {
        // Python re: \w = chữ/số Unicode hoặc _. JVM UCC còn nhận mark/joiner/connector.
        // Không dùng \b JVM để tránh bỏ sót key ngay sau các ký tự đó.
        val word = "[\\p{L}\\p{N}_]"
        val boundary = "(?:(?<!$word)(?=$word)|(?<=$word)(?!$word))"
        return Pattern.compile(p.replace("\\b", boundary),
            Pattern.MULTILINE or Pattern.UNICODE_CHARACTER_CLASS or
                (if (ignoreCase) Pattern.CASE_INSENSITIVE or Pattern.UNICODE_CASE else 0))
    }
    private fun blocked(reason: SummaryBlockReason) = SummarySourceCheck(MASK, setOf(reason))
    private fun badUnicode(s: String): Boolean {
        var i=0
        while(i<s.length) {
            val c=s[i]
            if(c.code<32 && c!='\n' && c!='\t') return true
            if(c.isHighSurrogate()) { if(i+1>=s.length || !s[i+1].isLowSurrogate()) return true; i+=2 }
            else { if(c.isLowSurrogate()) return true; i++ }
        }
        return false
    }
    fun inspectMessages(parts: List<String>): SummarySourceCheck {
        if(parts.size>MAX_SOURCE_MESSAGES) return blocked(SummaryBlockReason.TOO_LONG)
        var size=0L
        for(p in parts) { if(p.length>2*MAX_SOURCE_CHARS) return blocked(SummaryBlockReason.TOO_LONG); size+=p.codePointCount(0,p.length).toLong()+1; if(size>MAX_SOURCE_CHARS+1L) return blocked(SummaryBlockReason.TOO_LONG) }
        return inspect(parts.joinToString("\n"))
    }
    fun inspect(source: String?): SummarySourceCheck {
        if(source==null) return blocked(SummaryBlockReason.INVALID_TEXT)
        if(source.length>2*MAX_SOURCE_CHARS || source.codePointCount(0,source.length)>MAX_SOURCE_CHARS) return blocked(SummaryBlockReason.TOO_LONG)
        if(badUnicode(source)) return blocked(SummaryBlockReason.INVALID_TEXT)
        val s=Normalizer.normalize(source,Normalizer.Form.NFC).trim { it.isWhitespace() || it=='\u0085' }
        val spans=mutableListOf<Span>(); val reasons=linkedSetOf<SummaryBlockReason>()
        var hideAll=false
        fun match(pattern: Pattern, reason: SummaryBlockReason, full: Boolean=false) {
            val m=pattern.matcher(s)
            while(m.find()) { reasons+=reason; spans+=Span(m.start(),m.end()); if(full) hideAll=true }
        }
        val evasionReasons = SecretLabelEvasions.reasons(s)
        if(evasionReasons.isNotEmpty()) { reasons += evasionReasons; hideAll = true }
        val view = detectionView(s)
        for((reason, pattern) in vn) if(pattern.matcher(view).find()) {
            reasons += reason
            hideAll = true // Che toàn nguồn: không ánh xạ offset sai sau bỏ dấu/NFD/LF.
        }
        pc.forEachIndexed { i,p -> match(p,SummaryBlockReason.PC_UNSAFE, i in setOf(3,4,6,7,8)) }
        for(p in listOf(credentials,bearer,cookie,jwt)) match(p,SummaryBlockReason.CREDENTIAL)
        match(otp,SummaryBlockReason.OTP); match(cardLabel,SummaryBlockReason.CARD); match(email,SummaryBlockReason.EMAIL)
        // Quét số tuyến tính: tránh regex lặp vô hạn/stack overflow trên dãy số dài.
        var i=0
        while(i<s.length) {
            if(s[i] !in '0'..'9') { i++; continue }
            val start=i;val digits=StringBuilder()
            while(i<s.length) {
                if(s[i] in '0'..'9') { digits.append(s[i]);i++ }
                else if(s[i] in " -" && i+1<s.length && s[i+1] in '0'..'9') i++
                else break
            }
            if(digits.length in 13..19 && luhn(digits)) { spans+=Span(start,i);reasons+=SummaryBlockReason.CARD }
        }
        // Credential có thể nhiều dòng; không để phần giá trị chưa khớp xuất hiện ở bản che.
        if(hideAll || SummaryBlockReason.CREDENTIAL in reasons || SummaryBlockReason.PC_UNSAFE in reasons) return SummarySourceCheck(MASK,reasons)
        if(spans.isEmpty()) return SummarySourceCheck(s,reasons)
        val ordered=spans.sortedBy { it.start }; val out=StringBuilder();var cursor=0;var start=ordered[0].start;var end=ordered[0].end
        for(span in ordered.drop(1)) {
            if(span.start<=end) end=maxOf(end,span.end)
            else { out.append(s,cursor,start).append(MASK);cursor=end;start=span.start;end=span.end }
        }
        out.append(s,cursor,start).append(MASK).append(s,end,s.length)
        return SummarySourceCheck(out.toString(),reasons)
    }
    private fun luhn(digits: CharSequence): Boolean {
        var total=0;var twice=false
        for(i in digits.indices.reversed()) { var n=digits[i]-'0'; if(twice) { n*=2;if(n>9)n-=9 };total+=n;twice=!twice }
        return total%10==0
    }
}
