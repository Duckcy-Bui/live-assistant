package vn.live.assistant.bimat

import android.content.Context
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Before
import org.junit.Test
import vn.live.assistant.brain.LedgerTestEnvironment
import vn.live.assistant.phien.PhienChung
import java.io.File
import java.security.KeyStore
import java.util.UUID
import javax.crypto.AEADBadTagException
import javax.crypto.SecretKey

/**
 * Chạy trên máy (AndroidKeyStore thật): KeystoreAesGcm + KhoKey. Alias test riêng `la_test_<uuid>`, KHÔNG đụng alias thật
 * của app (la_shopaikey_v1) hay tệp key thật; chuỗi bí mật là chuỗi giả, không phải key. Thư mục test nằm trong
 * noBackupFilesDir/key-instrumentation/<uuid>, xoá sau mỗi ca.
 */
class KhoKeyKeystoreInstrumentationTest {
    private val GIA = "fixture-only-not-a-key-instrumentation-0123"
    private lateinit var ctx: Context
    private lateinit var alias: String
    private lateinit var thuMuc: File

    private fun ks() = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }

    @Before fun chuanBi() {
        ctx = LedgerTestEnvironment.instrumentation.targetContext
        alias = "la_test_" + UUID.randomUUID().toString().take(8)
        thuMuc = File(ctx.noBackupFilesDir, "key-instrumentation/${UUID.randomUUID()}")
        assertFalse(ks().containsAlias(alias))
    }

    @After fun don() {
        runCatching { ks().deleteEntry(alias) }
        thuMuc.deleteRecursively()
    }

    @Test fun maHoaGiaiMaKhoaThatVaKhongXuatDuoc() {
        val m = KeystoreAesGcm(alias)
        val ro = GIA.toByteArray(Charsets.US_ASCII)
        val aad = "la-key-v1:lak-test".toByteArray()
        val (iv1, ma1) = m.maHoa(ro, aad)
        val (iv2, ma2) = m.maHoa(ro, aad)
        assertEquals(12, iv1.size)
        assertFalse(iv1.contentEquals(iv2))                              // IV ngẫu nhiên mỗi lần
        assertFalse(ma1.contentEquals(ma2))
        assertFalse(String(ma1, Charsets.ISO_8859_1).contains(GIA))
        assertArrayEquals(ro, m.giaiMa(iv1, ma1, aad))
        assertArrayEquals(ro, m.giaiMa(iv2, ma2, aad))
        // khoá nằm trong AndroidKeyStore, không lấy được byte khoá
        assertTrue(ks().containsAlias(alias))
        assertNull((ks().getKey(alias, null) as SecretKey).encoded)
    }

    @Test fun aadSaiHoacBanMaBiSuaBiTuChoi() {
        val m = KeystoreAesGcm(alias)
        val (iv, ma) = m.maHoa(GIA.toByteArray(Charsets.US_ASCII), "la-key-v1:lak-1".toByteArray())
        try { m.giaiMa(iv, ma, "la-key-v1:lak-2".toByteArray()); fail("AAD sai phải bị từ chối") }
        catch (_: AEADBadTagException) {}
        val sua = ma.copyOf().also { it[0] = (it[0].toInt() xor 1).toByte() }
        try { m.giaiMa(iv, sua, "la-key-v1:lak-1".toByteArray()); fail("bản mã bị sửa phải bị từ chối") }
        catch (_: AEADBadTagException) {}
    }

    @Test fun khoKeyLuuDocTrongNoBackupVaTepKhongChuaChuoiRo() {
        val kho = KhoKey(thuMuc, KeystoreAesGcm(alias))
        assertNull(kho.luu(GIA.toCharArray(), "lak-test"))
        assertEquals(GIA, kho.doc())
        assertEquals("lak-test", kho.nhan())
        val tep = File(thuMuc, KhoKey.TEN_TEP)
        assertTrue(tep.canonicalPath.startsWith(ctx.noBackupFilesDir.canonicalPath + File.separator))
        assertFalse(String(tep.readBytes(), Charsets.ISO_8859_1).contains(GIA))
        // mở lại bằng đối tượng mới (cùng alias) vẫn đọc được
        assertEquals(GIA, KhoKey(thuMuc, KeystoreAesGcm(alias)).doc())
    }

    @Test fun suaNhanTrongTepThiKhongGiaiMaDuoc() {
        val kho = KhoKey(thuMuc, KeystoreAesGcm(alias))
        kho.luu(GIA.toCharArray(), "lak-1")
        val tep = File(thuMuc, KhoKey.TEN_TEP)
        val b = tep.readBytes()
        val i = String(b, Charsets.ISO_8859_1).indexOf("lak-1")
        b[i + 4] = '2'.code.toByte()
        tep.writeBytes(b)
        assertEquals("lak-2", kho.nhan())
        assertNull(kho.doc())
    }

    @Test fun xoaXoaTepVaKhoaKeystore() {
        val kho = KhoKey(thuMuc, KeystoreAesGcm(alias))
        kho.luu(GIA.toCharArray(), "lak-test")
        assertTrue(ks().containsAlias(alias))
        assertTrue(kho.xoa())
        assertFalse(ks().containsAlias(alias))
        assertFalse(kho.coKey()); assertNull(kho.doc())
        // lưu lại sau khi xoá: sinh khoá mới, đọc được
        assertNull(kho.luu("fixture-only-second-0987".toCharArray(), "lak-test"))
        assertEquals("fixture-only-second-0987", kho.doc())
    }

    @Test fun appDungNoBackupFilesDir() {
        // Chỉ kiểm thư mục; không tạo/đọc khoá hay tệp key thật của app
        assertEquals(ctx.noBackupFilesDir.canonicalPath, PhienChung.khoKey(ctx).thuMuc.canonicalPath)
        assertNotEquals(ctx.filesDir.canonicalPath, PhienChung.khoKey(ctx).thuMuc.canonicalPath)
    }
}
