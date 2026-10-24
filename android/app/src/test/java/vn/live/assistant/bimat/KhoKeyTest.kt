package vn.live.assistant.bimat

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/** AES-GCM thật của JVM với khoá ngẫu nhiên trong RAM, thay Android Keystore. Không key thật. */
private class MaHoaGia : MaHoaKey {
    var khoa: ByteArray? = ByteArray(32).also { SecureRandom().nextBytes(it) }
    var daXoa = false
    override fun maHoa(ro: ByteArray, aad: ByteArray): Pair<ByteArray, ByteArray> {
        val iv = ByteArray(12).also { SecureRandom().nextBytes(it) }
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.ENCRYPT_MODE, SecretKeySpec(khoa!!, "AES"), GCMParameterSpec(128, iv)); c.updateAAD(aad)
        return iv to c.doFinal(ro)
    }
    override fun giaiMa(iv: ByteArray, ma: ByteArray, aad: ByteArray): ByteArray {
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.DECRYPT_MODE, SecretKeySpec(khoa ?: error("khong_co_khoa"), "AES"), GCMParameterSpec(128, iv)); c.updateAAD(aad)
        return c.doFinal(ma)
    }
    override fun xoaKhoa() { khoa = null; daXoa = true }
}

class KhoKeyTest {
    @get:Rule val tmp = TemporaryFolder()
    private val KEY_GIA = "fixture-only-not-a-real-key-0123456789"
    private val ma = MaHoaGia()
    private fun kho() = KhoKey(tmp.root, ma)

    @Test fun luuDocNhanVaXoaMangKey() {
        val k = kho()
        assertFalse(k.coKey()); assertNull(k.doc()); assertNull(k.nhan())
        val mang = KEY_GIA.toCharArray()
        assertNull(k.luu(mang, "lak-1"))
        assertTrue(mang.all { it == '\u0000' })                    // mảng key bị xoá sau khi lưu
        assertTrue(k.coKey())
        assertEquals("lak-1", k.nhan())
        assertEquals(KEY_GIA, k.doc())
        assertEquals(KEY_GIA, KhoKey(tmp.root, ma).doc())          // mở lại từ tệp
        assertFalse(java.io.File(tmp.root, KhoKey.TEN_TEP + ".tam").exists())
    }

    @Test fun tepKhongChuaKeyRo() {
        kho().luu(KEY_GIA.toCharArray(), "lak-1")
        val bytes = java.io.File(tmp.root, KhoKey.TEN_TEP).readBytes()
        val s = String(bytes, Charsets.ISO_8859_1)
        assertFalse(s.contains(KEY_GIA)); assertFalse(s.contains("fixture-only"))
    }

    @Test fun kiemKeyVaNhan() {
        assertEquals("rong", kho().luu(CharArray(0), "lak-1"))
        assertEquals("ky_tu_khong_hop_le", kho().luu("có dấu".toCharArray(), "lak-1"))
        assertEquals("ky_tu_khong_hop_le", kho().luu("abc def".toCharArray(), "lak-1"))
        assertEquals("qua_dai", kho().luu(CharArray(513) { 'a' }, "lak-1"))
        assertEquals("nhan_khong_hop_le", kho().luu(KEY_GIA.toCharArray(), ""))
        assertEquals("nhan_khong_hop_le", kho().luu(KEY_GIA.toCharArray(), "nhãn có dấu"))
        // nhãn là một mẩu của key: từ chối, không để key lộ qua nhãn
        assertEquals("nhan_trung_key", kho().luu(KEY_GIA.toCharArray(), "0123"))
        assertFalse(kho().coKey())
    }

    @Test fun suaNhanTrongTepHoacMatKhoaThiKhongDocDuoc() {
        kho().luu(KEY_GIA.toCharArray(), "lak-1")
        val f = java.io.File(tmp.root, KhoKey.TEN_TEP)
        val b = f.readBytes()
        val i = String(b, Charsets.ISO_8859_1).indexOf("lak-1")
        b[i + 4] = '2'.code.toByte()                                // đổi nhãn lak-1 → lak-2: AAD sai, GCM từ chối
        f.writeBytes(b)
        assertEquals("lak-2", kho().nhan())
        assertNull(kho().doc())
        kho().luu(KEY_GIA.toCharArray(), "lak-1")
        ma.khoa = ByteArray(32)                                     // khoá Keystore đổi/mất
        assertNull(kho().doc())
        f.writeBytes(byteArrayOf(1, 2, 3))                          // tệp hỏng
        assertNull(kho().doc()); assertNull(kho().nhan())
    }

    @Test fun nhanChuaCaKeyNganBiTuChoi() {
        assertEquals("nhan_trung_key", kho().luu("qA7".toCharArray(), "qA7"))
        assertEquals("nhan_trung_key", kho().luu("qA7".toCharArray(), "x-qA7-y"))
        assertFalse(kho().coKey())
        assertNull(kho().luu("qA7".toCharArray(), "lak-1"))      // nhãn khác: được
    }

    @Test fun loiMaHoaHoacGhiTraMaLoiVaGiuKeyCu() {
        val hong = object : MaHoaKey {
            override fun maHoa(ro: ByteArray, aad: ByteArray): Pair<ByteArray, ByteArray> = throw IllegalStateException("gia")
            override fun giaiMa(iv: ByteArray, ma: ByteArray, aad: ByteArray) = byteArrayOf()
            override fun xoaKhoa() {}
        }
        val mang = KEY_GIA.toCharArray()
        assertEquals("ghi_loi", KhoKey(tmp.root, hong).luu(mang, "lak-1"))
        assertTrue(mang.all { it == '\u0000' })
        // tệp tạm là thư mục: ghi lỗi → mã lỗi, key cũ còn nguyên
        val k = kho()
        k.luu(KEY_GIA.toCharArray(), "lak-1")
        val truoc = java.io.File(tmp.root, KhoKey.TEN_TEP).readBytes()
        assertTrue(java.io.File(tmp.root, KhoKey.TEN_TEP + ".tam").mkdir())
        assertEquals("ghi_loi", k.luu("fixture-only-next-key".toCharArray(), "lak-2"))
        assertArrayEquals(truoc, java.io.File(tmp.root, KhoKey.TEN_TEP).readBytes())
        assertEquals(KEY_GIA, k.doc())
    }

    @Test fun xoaXoaTepVaKhoa() {
        val k = kho()
        k.luu(KEY_GIA.toCharArray(), "lak-1")
        assertTrue(k.xoa())
        assertFalse(k.coKey()); assertNull(k.doc()); assertTrue(ma.daXoa)
    }

    @Test fun luuLaiThayKeyCu() {
        val k = kho()
        k.luu(KEY_GIA.toCharArray(), "lak-1")
        k.luu("fixture-only-second-key-xyz".toCharArray(), "lak-2")
        assertEquals("lak-2", k.nhan()); assertEquals("fixture-only-second-key-xyz", k.doc())
        assertArrayEquals(arrayOf(KhoKey.TEN_TEP), tmp.root.list()!!.sortedArray())
    }
}
