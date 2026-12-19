package dev.jennifer.vigiaponte

import org.json.JSONObject

/**
 * One message seen in a notification, in the shape the OpenClaw hook expects.
 * Pure Kotlin + org.json so it is unit-tested on the JVM.
 */
data class Event(val device: String, val app: String, val contact: String, val text: String) {
    fun toJson(): String = JSONObject()
        .put("source", "bridge-android")
        .put("device", device)
        .put("app", app)
        .put("contact", contact)
        .put("text", text)
        .toString()

    /** Same message twice (Android re-posts a notification when it is updated): send it once. */
    fun key(): String = "$app|$contact|$text"
}

object Apps {
    /**
     * The apps OpenClaw's own Android app never forwards (it has native channels for them, but those
     * channels cannot read a child's private messages). The bridge covers exactly these by default.
     */
    val DEFAULT = linkedMapOf(
        "com.discord" to "Discord",
        "org.telegram.messenger" to "Telegram",
        "org.thunderdog.challegram" to "Telegram X",
        "org.thoughtcrime.securesms" to "Signal",
    )

    /** Extra apps a parent can switch on in the bridge (OpenClaw's app can also forward these). */
    val OPTIONAL = linkedMapOf(
        "com.roblox.client" to "Roblox",
        "com.instagram.android" to "Instagram",
        "com.zhiliaoapp.musically" to "TikTok",
        "com.whatsapp" to "WhatsApp",
        "com.android.shell" to "Demo (adb)",
    )

    fun label(pkg: String): String? = DEFAULT[pkg] ?: OPTIONAL[pkg]
}

object Parse {
    /**
     * Discord and Telegram put the sender in the title ("Alex_17" or "Alex_17 (#general)") and the
     * message in the text. Summary lines like "3 new messages" carry no message and are skipped.
     */
    fun contact(title: String?): String =
        (title ?: "").replace(Regex("""\s*\(.*\)\s*$"""), "").replace(Regex("""\s*[:·]\s*$"""), "").trim().ifEmpty { "unknown" }

    fun isSummary(text: String): Boolean =
        Regex("""^\d+ (new )?(messages?|mensagens?( novas)?)$""", RegexOption.IGNORE_CASE).matches(text.trim())

    fun event(device: String, pkg: String, title: String?, text: String?): Event? {
        val app = Apps.label(pkg) ?: return null
        val body = (text ?: "").trim()
        if (body.isEmpty() || isSummary(body)) return null
        return Event(device, app, contact(title), body.take(2000))
    }
}
