package vn.live.assistant.nho

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.attribute.PosixFilePermissions as P

class CoNhoTest {
    @get:Rule val tmp=TemporaryFolder()
    @Test fun optInDungKhoaVaKieuKhongMoMacDinh() {
        for (v in listOf(null,"", "{}", "true", "{\"memory_ui\":false}", "{\"memory_ui\":1}",
            "{\"memory_ui\":\"true\"}", "{\"memory_ui\":true,\"extra\":true}",
            "{\"memory_ui\":true,\"memory_ui\":true}", " ".repeat(257))) assertFalse(CoNho.doc(v))
        assertTrue(CoNho.doc("{\"memory_ui\":true}"))
    }
    @Test fun fileVangQuyenSaiSymlinkHardlinkBiChan() {
        val root=tmp.newFolder().toPath(); assertFalse(CoNho.docTep(root)); assertFalse(Files.exists(root.resolve("a5")))
        val dir=root.resolve("a5/in"); Files.createDirectories(dir)
        val path=dir.resolve("memory-ui.json")
        Files.createFile(path,P.asFileAttribute(P.fromString("rw-------")))
        Files.write(path,"{\"memory_ui\":true}".toByteArray())
        assertTrue(CoNho.docTep(root))
        Files.setPosixFilePermissions(path,P.fromString("rw-r--r--")); assertFalse(CoNho.docTep(root))
        Files.setPosixFilePermissions(path,P.fromString("rw-------")); val link=dir.resolve("other")
        Files.createLink(link,path); assertFalse(CoNho.docTep(root)); Files.delete(link)
        Files.move(path,link); Files.createSymbolicLink(path,link); assertFalse(CoNho.docTep(root))
    }
    @Test fun chanNoiDungVuotGioiHanVaParentSymlink() {
        val root=tmp.newFolder().toPath(); val elsewhere=tmp.newFolder().toPath()
        Files.createSymbolicLink(root.resolve("a5"),elsewhere); Files.createDirectory(elsewhere.resolve("in"))
        val path=elsewhere.resolve("in/memory-ui.json")
        Files.createFile(path,P.asFileAttribute(P.fromString("rw-------")))
        Files.write(path,"{\"memory_ui\":true}".toByteArray()); assertFalse(CoNho.docTep(root))
        Files.delete(root.resolve("a5")); Files.createDirectories(root.resolve("a5/in"))
        val real=root.resolve(CoNho.TEP); Files.createFile(real,P.asFileAttribute(P.fromString("rw-------")))
        Files.write(real,("{\"memory_ui\":true}"+" ".repeat(256)).toByteArray()); assertFalse(CoNho.docTep(root))
    }
}
