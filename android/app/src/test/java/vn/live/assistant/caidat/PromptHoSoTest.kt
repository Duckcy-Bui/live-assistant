package vn.live.assistant.caidat

import org.junit.Assert.*
import org.junit.Test
import vn.live.assistant.brain.StreamJson
import vn.live.assistant.brain.PromptBuilder
import vn.live.assistant.phien.CauHinhTraLoi
import java.io.File
import java.util.Base64

class PromptHoSoTest {
    private fun asset() = File("build/generated/profile-prompt-assets/profiles/system-prompts.json").readText(Charsets.UTF_8)
    private fun chung() = CauHinhTraLoi.hoSo(File("src/main/assets/profiles/catalog.json").readText(Charsets.UTF_8)).get()
    @Test fun bonHoSoByteAndroidBangVectorLoaderPCVaBodyKhongDoiByte() {
        val old = chung(); val catalog = PromptHoSo.doc(asset(), old)
        val v = javaClass.getResourceAsStream("/caidat/prompt-pc-24739b6c.json")!!.use { StreamJson.parse(String(it.readBytes(), Charsets.UTF_8)) as Map<*, *> }
        val cases = v["cases"] as List<*>
        assertEquals(4, cases.size)
        for (item in cases) {
            val row = item as Map<*, *>; val profile = catalog.lay(row["id"] as String)
            assertArrayEquals(Base64.getDecoder().decode(row["base64"] as String), profile.systemPrompt.toByteArray(Charsets.UTF_8))
            assertEquals(profile.systemPrompt, PromptBuilder.build(profile, "fixture")["system"])
            assertEquals(old.initialPrompt, profile.initialPrompt) // Chưa nối STT.
        }
        assertArrayEquals(old.systemPrompt.toByteArray(Charsets.UTF_8), catalog.lay("chung").systemPrompt.toByteArray(Charsets.UTF_8))
    }
    @Test fun coTatHoacChonChungTraChinhObjectCuKhongDocAssetHayPrefsKhiTat() {
        val old = chung()
        assertSame(old, chonPromptHoSo(old, false, { error("prefs must not read") }, { error("asset must not read") }))
        for (id in listOf(null, "chung")) assertSame(old, chonPromptHoSo(old, true, { id }, { error("asset must not read") }))
        val before = StreamJson.encode(PromptBuilder.build(old, "fixture"))
        assertEquals(before, StreamJson.encode(PromptBuilder.build(chonPromptHoSo(old, false, { "code" }, { error("unused") }), "fixture")))
        assertEquals(before, StreamJson.encode(PromptBuilder.build(chonPromptHoSo(old, true, { "chung" }, { error("unused") }), "fixture")))
    }
    @Test fun coBatDungIdDaLuuKhongLayNhamRadioNhipHoacDefault() {
        val old = chung(); val catalog = PromptHoSo.doc(asset(), old)
        assertEquals("code", chonPromptHoSo(old, true, { "code" }, { catalog }).id)
        try { chonPromptHoSo(old, true, { "unknown" }, { catalog }); fail("unknown must fail") } catch (_: IllegalStateException) {}
        try { chonPromptHoSo(old, true, { error("read failure") }, { catalog }); fail("read must fail") } catch (_: IllegalStateException) {}
    }
    @Test fun byteHashSizeVaChungSaiKhongDuocNhan() {
        val old = chung(); val s = asset()
        for (bad in listOf(s.replace("\"system_bytes\":", "\"system_bytes\": true,\"wrong\":"), s.replace("Bạn là Live Assistant", "Sai"), s.replace("\"id\": \"code\"", "\"id\": \"chung\""))) {
            try { PromptHoSo.doc(bad, old); fail("bad asset must fail") } catch (_: Exception) {}
        }
    }
}
