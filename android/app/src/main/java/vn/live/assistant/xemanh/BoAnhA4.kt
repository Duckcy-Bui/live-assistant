package vn.live.assistant.xemanh

import java.security.MessageDigest

// A4 (lead 11:42, la-po docs/spec/android-a4-cases.md d5fb9c0): bộ 14 ảnh nguồn tự tạo từ tests/fixtures/g2 tại main
// 3c35b5a, đóng vào assets/a4/ nguyên byte. SHA ghim đúng bảng "Hash nguồn trước buổi" của tài liệu; ảnh lệch SHA thì
// màn xem ảnh không hiện. Thứ tự theo 15 câu A4 (L01 dùng lại general-01).
data class Ca(val id: String, val anh: String)

object BoAnhA4 {
    val SHA256: Map<String, String> = mapOf(
        "code-02" to "1f638117724d6fec1d6b22768e341d1327a5c332074f2b06cf68ce75d943d854",
        "code-03" to "86790d1ec42cf1f5d35da44dba5d3ada9d0318f8a339a5bfbd743e8c7001d680",
        "docs-01" to "b89d9b47d6e31873a744afdb77b036da93f349ea8a3ada1d04e1e9d86450f084",
        "docs-02" to "c43fcd682d0299d9c59893002750e1bc4c9355a1a1a3f3a16108dc1d1ea7466a",
        "docs-04" to "d22704c522ac2fbf95e4302007db985c83ed7223b0d7d6d57db9a9c6e02ae831",
        "docs-05" to "b5eb620b26c5dc047b02917dc242badd68e091d8cb834a511bef82779268c29e",
        "general-01" to "6ea1927cb6447a31b488f5ca6a6f87833a70b3f8fd1b6602e5e57c4b835cad64",
        "general-05" to "3d5297886333e101e80dd7e402219687b0ed86ae7aee69950c96132b00ebc68b",
        "limit-black" to "7efdbbfeb59ec43fc9584c5027bfb5a906d7980f68ffa20f617083617c6cf574",
        "limit-obscured-number" to "043f655a4f1570ce3f91f8db354e1d1cd43b33e519778edd8f98b0edf7320c92",
        "limit-occluded-button" to "61efbd4bd0ffc74c6dab91ec68969a8f714212aa0884411bcd853bcb960d4b5f",
        "limit-tiny-text" to "8aafd8245b4f71356113090f5d493dddfbbf9af4e8a77b0a9907bf8aade8798b",
        "nest-01" to "8935c895702e1c55b1efa0f2e3c88872c0b2bb0946c4c79a7afc7552a095ecf6",
        "nest-02" to "86d6684c0698104cb18ba9fb263b6cc8f603fec78e53270e8ad0474a3a26d3ca",
    )

    val CA: List<Ca> = listOf(
        Ca("A4-G01", "general-01"),
        Ca("A4-G02", "general-05"),
        Ca("A4-G03", "docs-01"),
        Ca("A4-G04", "docs-02"),
        Ca("A4-G05", "docs-05"),
        Ca("A4-G06", "nest-02"),
        Ca("A4-G07", "nest-01"),
        Ca("A4-G08", "code-03"),
        Ca("A4-G09", "code-02"),
        Ca("A4-G10", "docs-04"),
        Ca("A4-L01", "general-01"),
        Ca("A4-L02", "limit-obscured-number"),
        Ca("A4-L03", "limit-occluded-button"),
        Ca("A4-L04", "limit-black"),
        Ca("A4-L05", "limit-tiny-text"),
    )

    fun tep(anh: String) = "a4/$anh.png"

    fun sha256(b: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(b).joinToString("") { "%02x".format(it) }

    /** true chỉ khi [anh] có trong bảng ghim và byte đúng SHA. */
    fun dungSha(anh: String, b: ByteArray): Boolean = SHA256[anh]?.let { it == sha256(b) } ?: false
}
