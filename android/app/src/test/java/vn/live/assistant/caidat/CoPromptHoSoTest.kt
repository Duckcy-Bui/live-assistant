package vn.live.assistant.caidat

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.nio.file.Files
import java.nio.file.attribute.PosixFilePermissions

class CoPromptHoSoTest {
    @get:Rule val tmp = TemporaryFolder()
    @Test fun macDinhTatChiTrueDungMotField() {
        assertTrue(CoPromptHoSo.doc("{\"profile_prompt\":true}"))
        for (bad in listOf(null,"{}","{\"profile_prompt\":false}","{\"profile_prompt\":\"true\"}",
            "{\"profile_prompt\":1}","{\"profile_prompt\":true,\"extra\":0}","{\"profile_prompt\":true,\"profile_prompt\":true}"," ".repeat(257))) assertFalse(CoPromptHoSo.doc(bad))
        assertFalse(CoPromptHoSo.docTep(tmp.root.toPath())); assertEquals(0,tmp.root.listFiles()!!.size)
    }
    @Test fun filePhaiRieng600KhongTheoLinkHoacParentLink() {
        val root = tmp.root.toPath(); val dir = Files.createDirectories(root.resolve("a5/in")); val p=dir.resolve("profile-prompt.json")
        Files.write(p,"{\"profile_prompt\":true}".toByteArray());Files.setPosixFilePermissions(p,PosixFilePermissions.fromString("rw-------")); assertTrue(CoPromptHoSo.docTep(root))
        Files.setPosixFilePermissions(p,PosixFilePermissions.fromString("rw-r--r--"));assertFalse(CoPromptHoSo.docTep(root))
        Files.setPosixFilePermissions(p,PosixFilePermissions.fromString("rw-------")); val hard=dir.resolve("hard");Files.createLink(hard,p);assertFalse(CoPromptHoSo.docTep(root));Files.delete(hard)
        val orig=dir.resolve("original");Files.move(p,orig);Files.createSymbolicLink(p,orig);assertFalse(CoPromptHoSo.docTep(root))
        Files.delete(p);Files.move(orig,p);val moved=root.resolve("original-in");Files.move(dir,moved);Files.createSymbolicLink(dir,moved);assertFalse(CoPromptHoSo.docTep(root))
    }
}
