package vn.live.assistant.phien

import vn.live.assistant.brain.ProfileCatalog
import vn.live.assistant.brain.ProfileSpec
import vn.live.assistant.brain.StreamJson
import vn.live.assistant.brain.TokenRate

// A3 nối (lead 02:12): cấu hình lượt trả lời trên Android, giống máy tính: hồ sơ Chung từ profiles/ của repo
// (assets/profiles/catalog.json, sinh bằng android/tools/sinh_ho_so.py), Haiku 5.5 thinking tắt, 240 token (lead 00:12).
object CauHinhTraLoi {
    const val MODEL = "claude-haiku-5-5"
    const val MAX_TOKENS = 240

    /** Giá ghim (credit / 1 triệu token) theo server/brain/test_t496_prices.py, nhóm claude_code_max hệ số 1.
     *  Máy tính đọc giá từ shop; app chưa có mạng nên ghim. Lead đối chiếu giá shop trước GO. */
    val GIA_HAIKU_55 = TokenRate(input = "1", completion = "5", cacheRead = "0.25", cacheWrite = "1.25", adjustment = "1")

    /** Đọc catalog.json (cùng dạng test/resources/brain/profiles-v1.json của la-brain). */
    @Suppress("UNCHECKED_CAST")
    fun hoSo(json: String): ProfileCatalog {
        val d = StreamJson.parse(json) as Map<String, Any?>
        val files = d["files"] as Map<String, String>
        val specs = (d["specs"] as List<Map<String, String>>).map {
            ProfileSpec(it.getValue("id"), it.getValue("name"), it.getValue("system_prompt"), it.getValue("initial_prompt"))
        }
        return ProfileCatalog(d["shared"] as String, specs, d["default_profile"] as String) { f ->
            files[f] ?: throw IllegalArgumentException("missing_profile_file")
        }
    }
}
