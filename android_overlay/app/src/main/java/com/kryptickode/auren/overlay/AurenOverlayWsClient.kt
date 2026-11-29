package com.kryptikkode007.auren.overlay

import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import okio.ByteString.Companion.toByteString
import org.json.JSONObject
import java.util.Locale
import java.util.concurrent.TimeUnit

class AurenOverlayWsClient(
    private val context: Context,
    private val wsUrl: String = "ws://127.0.0.1:8766",
    private val onGrabFrameRequested: (() -> Unit)? = null
) : SensorEventListener {

    private val client = OkHttpClient.Builder()
        .pingInterval(10, TimeUnit.SECONDS)
        .build()

    private val mainHandler = Handler(Looper.getMainLooper())
    private var webSocket: WebSocket? = null
    private var isRunning = false
    private var lastImuSentMs = 0L

    private val sensorManager = context.getSystemService(Context.SENSOR_SERVICE) as SensorManager
    private val accelSensor: Sensor? = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)

    private var tts: TextToSpeech? = null

    fun start() {
        if (isRunning) return
        isRunning = true
        tts = TextToSpeech(context) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts?.language = Locale.US
            }
        }
        accelSensor?.let {
            sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME)
        }
        connect()
    }

    private fun connect() {
        if (!isRunning) return
        val request = Request.Builder().url(wsUrl).build()
        webSocket = client.newWebSocket(request, object : WebSocketListener() {
            override fun onMessage(webSocket: WebSocket, text: String) {
                val json = JSONObject(text)
                when (json.optString("cmd")) {
                    "tts_speak" -> {
                        val phrase = json.optString("text")
                        if (phrase.isNotEmpty()) {
                            tts?.speak(phrase, TextToSpeech.QUEUE_FLUSH, null, "auren_utterance")
                        }
                    }
                    "grab_frame" -> {
                        mainHandler.post { onGrabFrameRequested?.invoke() }
                    }
                }
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                scheduleReconnect()
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                scheduleReconnect()
            }
        })
    }

    private fun scheduleReconnect() {
        if (!isRunning) return
        mainHandler.postDelayed({ connect() }, 1500L)
    }

    override fun onSensorChanged(event: SensorEvent?) {
        if (event?.sensor?.type != Sensor.TYPE_ACCELEROMETER) return
        val now = System.currentTimeMillis()
        if (now - lastImuSentMs < 20L) return // 50Hz IMU stream
        lastImuSentMs = now

        val payload = JSONObject().apply {
            put("type", "imu")
            put("ax", event.values[0].toDouble())
            put("ay", event.values[1].toDouble())
            put("az", event.values[2].toDouble())
        }
        webSocket?.send(payload.toString())
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) = Unit

    fun sendManualEstop() {
        webSocket?.send("""{"type":"estop"}""")
    }

    fun sendSttTranscript(transcript: String) {
        val payload = JSONObject().apply {
            put("type", "stt")
            put("text", transcript)
        }
        webSocket?.send(payload.toString())
    }

    fun sendJpegFrame(jpegBytes: ByteArray) {
        webSocket?.send(jpegBytes.toByteString(0, jpegBytes.size))
    }

    fun stop() {
        isRunning = false
        sensorManager.unregisterListener(this)
        webSocket?.close(1000, "Overlay stopped")
        tts?.shutdown()
    }
}
