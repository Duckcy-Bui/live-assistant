package vn.live.assistant.bimat

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** AES-256-GCM với khoá sinh trong Android Keystore (không xuất ra được, không gắn xác thực người dùng). */
class KeystoreAesGcm(private val alias: String = "la_shopaikey_v1") : MaHoaKey {
    private fun ks() = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }

    private fun khoa(): SecretKey {
        (ks().getKey(alias, null) as? SecretKey)?.let { return it }
        val g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        g.init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setRandomizedEncryptionRequired(true)
            .build())
        return g.generateKey()
    }

    override fun maHoa(ro: ByteArray, aad: ByteArray): Pair<ByteArray, ByteArray> {
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.ENCRYPT_MODE, khoa())     // Keystore tự sinh IV ngẫu nhiên
        c.updateAAD(aad)
        val ma = c.doFinal(ro)
        return c.iv to ma
    }

    override fun giaiMa(iv: ByteArray, ma: ByteArray, aad: ByteArray): ByteArray {
        val k = ks().getKey(alias, null) as? SecretKey ?: throw IllegalStateException("khong_co_khoa")
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.DECRYPT_MODE, k, GCMParameterSpec(128, iv))
        c.updateAAD(aad)
        return c.doFinal(ma)
    }

    override fun xoaKhoa() { ks().deleteEntry(alias) }
}
