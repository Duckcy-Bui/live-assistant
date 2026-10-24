package vn.live.assistant.brain

import java.util.Base64

data class ProfileSpec(val id: String, val name: String, val systemFile: String, val initialPrompt: String)
data class BrainProfile(val id: String, val name: String, val systemPrompt: String, val initialPrompt: String)

/** Input là tài nguyên do app cung cấp, không đọc file/key hay tải prompt qua mạng. */
class ProfileCatalog(shared: String, specs: List<ProfileSpec>, private val defaultProfile: String = "chung",
                     readText: (String) -> String) {
    private val profiles: Map<String, BrainProfile>
    init {
        require(specs.map { it.id }.toSet() == setOf("code", "nestwidget", "viet-tai-lieu", "chung") && specs.size == 4)
        require(shared.toByteArray(Charsets.UTF_8).size <= 2400 && shared.trim().isNotEmpty())
        profiles = specs.associate { spec ->
            require(spec.name.isNotBlank() && spec.initialPrompt.isNotBlank())
            require(spec.initialPrompt.toByteArray(Charsets.UTF_8).size <= 300)
            require(Regex("[A-Za-z0-9_-]+\\.md").matches(spec.systemFile)) { "invalid_profile_path" }
            val privateText = readText(spec.systemFile)
            require(privateText.toByteArray(Charsets.UTF_8).size <= 2400 && privateText.trim().isNotEmpty())
            val system = shared.trim() + "\n\n" + privateText.trim()
            require(system.toByteArray(Charsets.UTF_8).size <= 2400)
            spec.id to BrainProfile(spec.id, spec.name, system, spec.initialPrompt)
        }
        require(defaultProfile in profiles)
    }
    fun get(id: String = defaultProfile): BrainProfile = profiles[id] ?: throw IllegalArgumentException("unknown_profile")
}

data class HistoryMessage(val role: String, val content: String) {
    init { require(role == "user" || role == "assistant") { "invalid_history_role" } }
}

object PromptBuilder {
    /** Body Anthropic thuần; chỉ mã hóa image RAM. STT initialPrompt không bao giờ vào body. */
    fun build(profile: BrainProfile, text: String, model: String = "claude-haiku-5-5",
              image: ByteArray? = null, history: List<HistoryMessage> = emptyList(),
              maxTokens: Int = 240, cacheSystemPrompt: Boolean = false,
              systemSuffix: String = ""): Map<String, Any?> {
        require(Regex("claude-[A-Za-z0-9_.:-]{1,128}").matches(model)) { "invalid_model" }
        require(maxTokens in 1..512) { "invalid_max_tokens" }
        val content = mutableListOf<Map<String, Any?>>()
        if (image != null) {
            require(image.size <= 5_000_000) { "invalid_image" }
            content += mapOf("type" to "image", "source" to mapOf("type" to "base64",
                "media_type" to "image/jpeg", "data" to Base64.getEncoder().encodeToString(image)))
        }
        content += mapOf("type" to "text", "text" to text)
        val messages = history.map { mapOf<String, Any?>("role" to it.role, "content" to it.content) } +
            mapOf("role" to "user", "content" to content)
        val suffix = if (systemSuffix.isEmpty()) "" else "\n\n$systemSuffix"
        val body = mutableMapOf<String, Any?>("model" to model, "max_tokens" to maxTokens,
            "stream" to true, "messages" to messages)
        // Bao gồm model có hậu tố ngày; không có temperature/top_p/top_k.
        if (model.startsWith("claude-haiku-5-5")) body["thinking"] = mapOf("type" to "disabled")
        body["system"] = if (!cacheSystemPrompt) profile.systemPrompt + suffix else buildList {
            add(mapOf("type" to "text", "text" to profile.systemPrompt,
                "cache_control" to mapOf("type" to "ephemeral", "ttl" to "5m")))
            if (suffix.isNotEmpty()) add(mapOf("type" to "text", "text" to suffix))
        }
        return body
    }
}
