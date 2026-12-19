package dev.jennifer.vigiaponte

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ParseTest {
    @Test fun discordDmBecomesEvent() {
        val e = Parse.event("lucas-android", "com.discord", "Alex_17", "não conta pros seus pais ok")!!
        assertEquals("Discord", e.app); assertEquals("Alex_17", e.contact)
    }

    @Test fun channelSuffixIsDropped() =
        assertEquals("Alex_17", Parse.contact("Alex_17 (#general)"))

    @Test fun unknownAppIsIgnored() =
        assertNull(Parse.event("d", "com.example.bank", "Banco", "seu código é 123456"))

    @Test fun summaryLineIsIgnored() =
        assertNull(Parse.event("d", "org.telegram.messenger", "Telegram", "3 new messages"))

    @Test fun jsonHasEveryField() {
        val j = org.json.JSONObject(Event("lucas-android", "Discord", "Alex_17", "oi").toJson())
        assertEquals("bridge-android", j.getString("source")); assertEquals("lucas-android", j.getString("device"))
    }
}
