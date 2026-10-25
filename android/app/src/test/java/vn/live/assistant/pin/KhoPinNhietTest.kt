package vn.live.assistant.pin

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.attribute.FileTime
import java.nio.file.attribute.PosixFilePermissions

class KhoPinNhietTest {
    @get:Rule val tmp = TemporaryFolder()
    private fun write(path: java.nio.file.Path, text: String) = Files.write(path, text.toByteArray(Charsets.UTF_8))
    private fun read(path: java.nio.file.Path) = String(Files.readAllBytes(path), Charsets.UTF_8)
    private val now = 1_800_000_000_000L
    private fun grant(id: String, created: Long = now) = GoPinNhiet(id, "T6_2c", created + 60_000)
    @Test fun file600Dir700ChiTrongFilesVaBonChiSo() {
        val files = tmp.root.toPath(); val kho = KhoPinNhiet(files)
        kho.mo(grant("fixture"), now).use { it.ghi(MauPin(20, 250, 0, 0, 0, now)) }
        val dir = files.resolve("pin-nhiet"); val path = dir.resolve("pin-$now-fixture.jsonl")
        assertEquals(PosixFilePermissions.fromString("rwx------"), Files.getPosixFilePermissions(dir))
        assertEquals(PosixFilePermissions.fromString("rw-------"), Files.getPosixFilePermissions(path))
        assertEquals(MauPin(20,250,0,0,0,now), MauPin.docJson(read(path)))
        assertEquals(listOf("pin-nhiet"), tmp.root.list()!!.toList())
    }
    @Test fun du120MauV2ClockLonKhongBiTranByteCuChanSom() {
        val files=tmp.root.toPath(); val kho=KhoPinNhiet(files)
        kho.mo(grant("full"),now).use { writer ->
            repeat(120) { writer.ghi(MauPin(100,Int.MIN_VALUE,0,6,Long.MAX_VALUE,Long.MAX_VALUE)) }
            try { writer.ghi(MauPin(100,0,0,0,1,now)); fail("120 cap") } catch (_: IllegalArgumentException) {}
        }
        val path=files.resolve("pin-nhiet/pin-$now-full.jsonl")
        assertEquals(120,Files.readAllLines(path).size)
        assertTrue(Files.size(path)>16_384)
        assertTrue(Files.size(path)<=TepPinNhiet.TOI_DA_TEP_BYTES)
    }
    @Test fun qua7NgayTheoThoiDiemTenFileKhongTheoMtime() {
        val files = tmp.root.toPath(); val kho = KhoPinNhiet(files)
        val old = now - KhoPinNhiet.GIU_MS - 1; val edge = now - KhoPinNhiet.GIU_MS
        kho.mo(grant("old", old), old).close(); kho.mo(grant("edge", edge), edge).close()
        val oldFile = files.resolve("pin-nhiet/pin-$old-old.jsonl"); Files.setLastModifiedTime(oldFile, FileTime.fromMillis(now))
        val other = files.resolve("pin-nhiet/not-a-battery-file"); write(other,"fixture-only")
        kho.donQuaHan(now)
        assertFalse(Files.exists(oldFile)); assertTrue(Files.exists(files.resolve("pin-nhiet/pin-$edge-edge.jsonl")))
        assertEquals("fixture-only", read(other))
    }
    @Test fun khongXoaHardlinkSymlinkHoacFileKhong600() {
        val files = tmp.root.toPath(); val kho = KhoPinNhiet(files); kho.mo(grant("init"),now).close()
        val dir = files.resolve("pin-nhiet"); val old = now - KhoPinNhiet.GIU_MS - 1
        val target = files.resolve("fixture-target"); write(target,"keep-fixture"); Files.setPosixFilePermissions(target, PosixFilePermissions.fromString("rw-------"))
        val sym = dir.resolve("pin-$old-sym.jsonl"); Files.createSymbolicLink(sym,target)
        val hard = dir.resolve("pin-$old-hard.jsonl"); Files.createLink(hard,target)
        val loose = dir.resolve("pin-$old-loose.jsonl"); write(loose,"keep-loose"); Files.setPosixFilePermissions(loose,PosixFilePermissions.fromString("rw-r--r--"))
        kho.donQuaHan(now)
        assertTrue(Files.isSymbolicLink(sym)); assertTrue(Files.exists(hard)); assertTrue(Files.exists(loose))
        assertEquals("keep-fixture",read(target))
    }
    @Test fun thuMucSymlinkHoacQuyenLongBiChanKhongChmod() {
        val files = tmp.root.toPath(); val other = Files.createDirectory(files.resolve("fixture-other")); val dir = files.resolve("pin-nhiet")
        Files.createSymbolicLink(dir,other)
        try { KhoPinNhiet(files).mo(grant("x"),now); fail("symlink must fail") } catch (_: IllegalArgumentException) {}
        assertTrue(Files.list(other).use { it.count() } == 0L)
        Files.delete(dir); Files.createDirectory(dir); Files.setPosixFilePermissions(dir,PosixFilePermissions.fromString("rwxr-xr-x"))
        try { KhoPinNhiet(files).mo(grant("x"),now); fail("permissions must fail") } catch (_: IllegalArgumentException) {}
        assertEquals(PosixFilePermissions.fromString("rwxr-xr-x"),Files.getPosixFilePermissions(dir))
    }
    @Test fun khongGhiDeFileDaCoHoacFileBiThay() {
        val files = tmp.root.toPath(); val kho = KhoPinNhiet(files); val g = grant("fixture")
        val writer = kho.mo(g,now); writer.ghi(MauPin(50,300,0,1,0,now))
        val path = files.resolve("pin-nhiet/pin-$now-fixture.jsonl")
        try { kho.mo(g,now); fail("no reuse") } catch (_: IllegalArgumentException) {}
        val original = files.resolve("pin-nhiet/original-fixture"); Files.move(path,original)
        write(path,"fixture-replacement"); Files.setPosixFilePermissions(path,PosixFilePermissions.fromString("rw-------"))
        try { writer.ghi(MauPin(49,300,0,1,60_000,now+60_000)); fail("changed identity") } catch (_: IllegalArgumentException) {}
        writer.close(); assertEquals("fixture-replacement",read(path))
        assertEquals(1,Files.readAllLines(original).size)
    }
}
