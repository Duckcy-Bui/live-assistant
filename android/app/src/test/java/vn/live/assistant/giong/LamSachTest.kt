package vn.live.assistant.giong

import org.junit.Assert.assertEquals
import org.junit.Test

class LamSachTest {
    @Test
    fun boMarkdownLinkUrlCode() {
        assertEquals("Mở README rồi chạy npm install.", lamSachDeDoc("Mở **README** rồi chạy `npm install`."))
        assertEquals("Xem hướng dẫn ở example.com nhé.", lamSachDeDoc("Xem [hướng dẫn](https://x.y/z) ở https://www.example.com/a/b nhé."))
        assertEquals("Bước đầu", lamSachDeDoc("## Bước đầu"))
        assertEquals("Mở app", lamSachDeDoc("1. Mở app"))
        assertEquals("", lamSachDeDoc("```\nrm -rf x\n```"))
        assertEquals("", lamSachDeDoc("**__**"))
        assertEquals("Đã lưu.", lamSachDeDoc("“Đã lưu.”"))
    }
}
