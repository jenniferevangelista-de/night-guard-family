package dev.jennifer.vigiaponte

import android.app.Notification
import android.content.Context
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import android.util.Log
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

/**
 * Reads the notifications of the chosen apps and hands each message to the family's OpenClaw Gateway
 * (POST /hooks/vigia-bridge). Nothing is stored on the phone and nothing goes anywhere else.
 */
class BridgeService : NotificationListenerService() {
    private val io = Executors.newSingleThreadExecutor()
    private val recent = ArrayDeque<String>()

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        val cfg = Config.load(this)
        if (!cfg.enabled || sbn.packageName !in cfg.apps) return
        val n = sbn.notification ?: return
        if (n.flags and Notification.FLAG_GROUP_SUMMARY != 0) return
        val x = n.extras
        val title = x.getCharSequence(Notification.EXTRA_TITLE)?.toString()
        // MessagingStyle keeps each message separately: take the newest one, not the whole thread
        val msgs = x.getParcelableArray(Notification.EXTRA_MESSAGES)
        val newest = msgs?.lastOrNull()?.let { (it as? android.os.Bundle)?.getCharSequence("text")?.toString() }
        val text = newest ?: x.getCharSequence(Notification.EXTRA_TEXT)?.toString()
        val ev = Parse.event(cfg.device, sbn.packageName, title, text) ?: return
        synchronized(recent) {
            if (ev.key() in recent) return
            recent.addLast(ev.key()); if (recent.size > 50) recent.removeFirst()
        }
        io.execute { send(this, cfg, ev) }
    }

    companion object {
        fun send(ctx: Context, cfg: Config, ev: Event): Int {
            return try {
                val c = URL(cfg.gateway.trimEnd('/') + "/hooks/vigia-bridge").openConnection() as HttpURLConnection
                c.requestMethod = "POST"
                c.connectTimeout = 8000; c.readTimeout = 20000
                c.setRequestProperty("Authorization", "Bearer ${cfg.token}")
                c.setRequestProperty("Content-Type", "application/json")
                c.setRequestProperty("Idempotency-Key", "ngb-" + ev.key().hashCode().toUInt().toString(16))
                c.doOutput = true
                c.outputStream.use { it.write(ev.toJson().toByteArray()) }
                val code = c.responseCode
                Log.i("NGBridge", "sent ${ev.app}/${ev.contact} -> $code")
                Config.lastStatus(ctx, "${ev.app} · ${ev.contact} → HTTP $code")
                code
            } catch (e: Exception) {
                Log.w("NGBridge", "send failed: ${e.javaClass.simpleName}")
                Config.lastStatus(ctx, "falhou: ${e.javaClass.simpleName}")
                -1
            }
        }
    }
}
