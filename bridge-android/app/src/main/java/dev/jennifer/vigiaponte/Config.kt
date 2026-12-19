package dev.jennifer.vigiaponte

import android.content.Context

data class Config(val gateway: String, val token: String, val device: String, val apps: Set<String>, val enabled: Boolean) {
    companion object {
        private const val P = "vigiaponte"

        fun load(ctx: Context): Config {
            val p = ctx.getSharedPreferences(P, Context.MODE_PRIVATE)
            return Config(
                gateway = p.getString("gateway", "http://10.0.2.2:18789") ?: "",
                token = p.getString("token", "") ?: "",
                device = p.getString("device", "lucas-android") ?: "",
                apps = p.getStringSet("apps", Apps.DEFAULT.keys) ?: Apps.DEFAULT.keys,
                enabled = p.getBoolean("enabled", true),
            )
        }

        fun save(ctx: Context, c: Config) {
            ctx.getSharedPreferences(P, Context.MODE_PRIVATE).edit()
                .putString("gateway", c.gateway).putString("token", c.token).putString("device", c.device)
                .putStringSet("apps", c.apps).putBoolean("enabled", c.enabled).apply()
        }

        fun lastStatus(ctx: Context, s: String) =
            ctx.getSharedPreferences(P, Context.MODE_PRIVATE).edit().putString("last", s).apply()

        fun last(ctx: Context): String = ctx.getSharedPreferences(P, Context.MODE_PRIVATE).getString("last", "—") ?: "—"
    }
}
