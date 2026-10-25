package vn.live.assistant.brain.memory

import java.text.Normalizer
import java.util.Locale
import java.util.regex.Pattern

/** E01–E04, cùng quy tắc memory_secret_labels.py; không biến đổi nguồn trả. */
internal object SecretLabelEvasions {
    private fun pattern(s: String): Pattern {
        val word = "[\\p{L}\\p{N}_]"
        val boundary = "(?:(?<!$word)(?=$word)|(?<=$word)(?!$word))"
        return Pattern.compile(s.replace("\\b", boundary), Pattern.UNICODE_CHARACTER_CLASS)
    }
    private val escapedZeroWidth = Pattern.compile("\\\\u(?:200[bcd]|feff)", Pattern.CASE_INSENSITIVE)
    private val rules = listOf(
        SummaryBlockReason.CREDENTIAL to pattern("\\b(?:m\\n*a\\n*t\\s*k\\n*h\\n*a\\n*u|k\\n*h\\n*o\\n*a\\s*a\\n*p\\n*i)\\b(?:\\s+(?:cua\\s+(?:toi|minh|ban|em)|dang\\s*nhap|ngan\\s*hang)){0,2}\\s*(?::|=|\\bla\\b|\\bis\\b)\\s*\\S"),
        SummaryBlockReason.IDENTITY to pattern("\\b(?:c\\n*c\\n*c\\n*d|c\\n*m\\n*n\\n*d|(?:so\\s*)?c\\n*a\\n*n\\s*c\\n*u\\n*o\\n*c(?:\\s*cong\\s*dan)?)\\b(?:\\s+(?:cua\\s+(?:toi|minh|ban|em)|dang\\s*nhap|ngan\\s*hang)){0,2}\\s*(?::|=|\\bla\\b|\\bis\\b)?\\s*[0-9]"),
    )
    fun reasons(text: String): Set<SummaryBlockReason> {
        val nfd = Normalizer.normalize(escapedZeroWidth.matcher(text).replaceAll("").replace("\\n", "\n"), Normalizer.Form.NFD)
        val view = buildString {
            var i = 0
            while (i < nfd.length) {
                val cp = nfd.codePointAt(i); i += Character.charCount(cp)
                if(cp in 0x200B..0x200D || cp == 0xFEFF) continue
                when(Character.getType(cp)) {
                    Character.NON_SPACING_MARK.toInt(), Character.COMBINING_SPACING_MARK.toInt(),
                    Character.ENCLOSING_MARK.toInt() -> Unit
                    else -> appendCodePoint(when(cp) {
                        in 0xFF10..0xFF19 -> cp-0xFF10+'0'.code
                        'đ'.code -> 'd'.code
                        'Đ'.code -> 'D'.code
                        else -> cp
                    })
                }
            }
        }.lowercase(Locale.ROOT)
        return rules.filter { it.second.matcher(view).find() }.map { it.first }.toSet()
    }
}
