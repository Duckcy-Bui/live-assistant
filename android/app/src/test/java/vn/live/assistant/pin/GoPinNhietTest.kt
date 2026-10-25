package vn.live.assistant.pin

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.attribute.PosixFilePermissions
import java.time.Instant

class GoPinNhietTest {
    @get:Rule val tmp = TemporaryFolder()
    private fun write(path: java.nio.file.Path, text: String) = Files.write(path, text.toByteArray(Charsets.UTF_8))
    private fun read(path: java.nio.file.Path) = String(Files.readAllBytes(path), Charsets.UTF_8)
    private val now = 1_800_000_000_000L
    private fun raw(end: Long = now + GoPinNhiet.TOI_DA_MS) =
        """{"version":1,"enabled":true,"run_id":"fixture","go_ref":"T6_2c","het_han":"${Instant.ofEpochMilli(end)}"}"""
    @Test fun strictGoKhongNhanBooleanVersionDisabledExtraKhongHanHoacHanQua2Gio() {
        assertNotNull(GoPinNhiet.doc(raw(), now))
        for (bad in listOf(raw(now), raw(now - 1), raw(now + GoPinNhiet.TOI_DA_MS + 1),
            raw().replace("\"version\":1", "\"version\":true"), raw().replace("\"enabled\":true", "\"enabled\":false"),
            raw().replace("\"enabled\":true", "\"enabled\":\"true\""),
            raw().replace("\"run_id\":\"fixture\"", "\"run_id\":\"../bad\""),
            raw().replace("{", "{\"extra\":1,"), raw().replace("{", "{\"version\":1,"),
            "{}", "fixture-not-json", " ".repeat(4097))) assertNull(GoPinNhiet.doc(bad, now))
    }
    @Test fun macDinhKhongTepKhongTaoFlagHoacThuMuc() {
        assertNull(GoPinNhiet.docTep(tmp.root.toPath(), now)); assertEquals(0, tmp.root.listFiles()!!.size)
    }
    @Test fun docTepChi600FileThuongMotLinkKhongTheoSymlink() {
        val files = tmp.root.toPath(); val go = Files.createDirectory(files.resolve("go")); val flag = go.resolve("pin-nhiet.json")
        write(flag, raw()); Files.setPosixFilePermissions(flag, PosixFilePermissions.fromString("rw-------"))
        assertNotNull(GoPinNhiet.docTep(files, now))
        Files.setPosixFilePermissions(flag, PosixFilePermissions.fromString("rw-r--r--")); assertNull(GoPinNhiet.docTep(files, now))
        Files.setPosixFilePermissions(flag, PosixFilePermissions.fromString("rw-------"))
        val link = go.resolve("hardlink"); Files.createLink(link, flag); assertNull(GoPinNhiet.docTep(files, now)); Files.delete(link)
        val target = go.resolve("original"); Files.move(flag, target); Files.createSymbolicLink(flag, target)
        assertNull(GoPinNhiet.docTep(files, now)); assertEquals(raw(), read(target))
    }
    @Test fun parentGoSymlinkVaFileQuaLonDeuTat() {
        val files = tmp.root.toPath(); val other = Files.createDirectory(files.resolve("fixture-other"))
        val flag = other.resolve("pin-nhiet.json"); write(flag, raw()); Files.setPosixFilePermissions(flag, PosixFilePermissions.fromString("rw-------"))
        Files.createSymbolicLink(files.resolve("go"), other); assertNull(GoPinNhiet.docTep(files, now))
        Files.delete(files.resolve("go")); Files.move(other, files.resolve("go"))
        write(files.resolve("go/pin-nhiet.json"), " ".repeat(4097)); assertNull(GoPinNhiet.docTep(files, now))
    }
}
