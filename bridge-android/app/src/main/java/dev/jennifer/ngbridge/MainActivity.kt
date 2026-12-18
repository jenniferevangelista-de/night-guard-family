package dev.jennifer.ngbridge

import android.app.Activity
import android.content.ComponentName
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.view.Gravity
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import kotlin.concurrent.thread

/** One screen for the parent: where the family's Gateway is, which apps to watch, and a test button. */
class MainActivity : Activity() {
    private val ink = Color.parseColor("#1B2140")
    private val night = Color.parseColor("#F4F1FF")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        render()
    }

    override fun onResume() { super.onResume(); render() }

    private fun listenerOn(): Boolean {
        val flat = Settings.Secure.getString(contentResolver, "enabled_notification_listeners") ?: return false
        return flat.contains(ComponentName(this, BridgeService::class.java).flattenToString())
    }

    private fun render() {
        val cfg = Config.load(this)
        val col = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 64, 48, 48); setBackgroundColor(night) }
        fun text(s: String, size: Float = 16f, bold: Boolean = false) = TextView(this).apply {
            text = s; textSize = size; setTextColor(ink); setPadding(0, 12, 0, 12)
            if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
        }.also { col.addView(it) }
        fun field(label: String, value: String, secret: Boolean = false): EditText {
            text(label, 13f)
            return EditText(this).apply {
                setText(value); setTextColor(ink)
                if (secret) inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            }.also { col.addView(it) }
        }

        text("🛡️ Night Guard Ponte", 26f, true)
        text("Lê as notificações dos apps escolhidos neste celular e entrega cada mensagem ao Night Guard " +
             "da família (OpenClaw). Nada fica guardado aqui e nada vai para outro lugar.", 15f)
        val access = text(if (listenerOn()) "✅ Acesso às notificações: ligado" else "⚠️ Acesso às notificações: desligado", 15f, true)
        access.gravity = Gravity.START
        col.addView(Button(this).apply {
            text = "Abrir acesso às notificações"
            setOnClickListener { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) }
        })
        val gw = field("Endereço do Gateway OpenClaw", cfg.gateway)
        val tk = field("Token do hook (hooks.token)", cfg.token, secret = true)
        val dev = field("Nome deste aparelho (family.json)", cfg.device)
        text("Apps vigiados", 13f, true)
        val boxes = (Apps.DEFAULT + Apps.OPTIONAL).map { (pkg, label) ->
            CheckBox(this).apply { text = label; isChecked = pkg in cfg.apps; setTextColor(ink) }.also { col.addView(it) } to pkg
        }
        val status = text("Último envio: ${Config.last(this)}", 13f)
        fun current() = Config(gw.text.toString().trim(), tk.text.toString().trim(), dev.text.toString().trim(),
            boxes.filter { it.first.isChecked }.map { it.second }.toSet(), true)
        col.addView(Button(this).apply {
            text = "Salvar"
            setOnClickListener { Config.save(this@MainActivity, current()); status.text = "Salvo." }
        })
        col.addView(Button(this).apply {
            text = "Enviar mensagem de teste"
            setOnClickListener {
                val c = current(); Config.save(this@MainActivity, c)
                status.text = "Enviando…"
                thread {
                    val code = BridgeService.send(this@MainActivity, c, Event(c.device, "Teste", "Night Guard Ponte", "teste de conexão, pode ignorar"))
                    runOnUiThread { status.text = if (code in 200..299) "✅ Gateway respondeu ($code)" else "❌ Sem resposta ($code)" }
                }
            }
        })
        setContentView(ScrollView(this).apply { addView(col) })
    }
}
