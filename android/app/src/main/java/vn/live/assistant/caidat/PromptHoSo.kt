package vn.live.assistant.caidat

import vn.live.assistant.brain.BrainProfile
import vn.live.assistant.brain.StreamJson
import java.security.MessageDigest

/** Prompt đã ghép ở build bằng Python; tuyệt đối không trim/normalize lần nữa ở Android. */
class PromptHoSo private constructor(private val muc: Map<String, BrainProfile>) {
    fun lay(id: String): BrainProfile = muc[id] ?: error("unknown_profile")
    companion object {
        const val ASSET = "profiles/system-prompts.json"
        fun doc(json: String, chung: BrainProfile): PromptHoSo {
            val d = StreamJson.parse(json) as Map<*, *>
            require(d.keys == setOf("schema_version", "default_profile", "manifest_sha256", "sources_sha256", "items"))
            require((d["schema_version"] as? StreamJson.Number)?.raw == "1" && d["default_profile"] == "chung")
            fun sha(s: Any?) = s is String && s.length == 64 && s.all { it in '0'..'9' || it in 'a'..'f' }
            val sources = d["sources_sha256"] as Map<*, *>
            require(sources.isNotEmpty() && sources.values.all(::sha) && sha(d["manifest_sha256"]) && sources["manifest.toml"] == d["manifest_sha256"])
            val rows = d["items"] as List<*>
            val profiles = rows.map { item ->
                val m = item as Map<*, *>
                require(m.keys == setOf("id", "name", "system_prompt", "system_bytes", "system_sha256"))
                val prompt = m["system_prompt"] as String
                val bytes = prompt.toByteArray(Charsets.UTF_8)
                require(bytes.size in 1..2400 && prompt.isNotBlank())
                require((m["system_bytes"] as? StreamJson.Number)?.raw == bytes.size.toString())
                val hash = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
                require(m["system_sha256"] == hash)
                val name = m["name"] as String; require(name.isNotBlank())
                // initialPrompt giữ Chung: lát này chỉ nối LLM, không đổi đường STT.
                BrainProfile(m["id"] as String, name, prompt, chung.initialPrompt)
            }
            require(profiles.size == 4 && profiles.map { it.id }.toSet() == setOf("chung", "code", "nestwidget", "viet-tai-lieu"))
            require(profiles.single { it.id == "chung" }.systemPrompt.toByteArray(Charsets.UTF_8).contentEquals(chung.systemPrompt.toByteArray(Charsets.UTF_8)))
            return PromptHoSo(profiles.associateBy { it.id })
        }
    }
}

/** Cờ tắt thì không đọc prefs/asset mới; Chung trả chính object cũ. ID lỗi không tự đoán hồ sơ. */
fun chonPromptHoSo(chung: BrainProfile, bat: Boolean, docId: () -> String?, docAsset: () -> PromptHoSo): BrainProfile {
    if (!bat) return chung
    val id = docId() ?: "chung"
    if (id == "chung") return chung
    return docAsset().lay(id)
}
