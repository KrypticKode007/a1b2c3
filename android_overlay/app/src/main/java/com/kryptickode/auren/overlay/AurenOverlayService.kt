package com.kryptickode.auren.overlay

import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.webkit.PermissionRequest
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import androidx.lifecycle.LifecycleService

class AurenOverlayService : LifecycleService() {
    private lateinit var wm: WindowManager
    private lateinit var container: FrameLayout
    private lateinit var podBox: LinearLayout
    private lateinit var bubbleBtn: Button
    private lateinit var webView: WebView
    private lateinit var params: WindowManager.LayoutParams
    private lateinit var wsClient: AurenOverlayWsClient
    private lateinit var cameraStreamer: AurenCameraStreamer
    private var expanded = true

    @SuppressLint("SetJavaScriptEnabled", "ClickableViewAccessibility")
    override fun onCreate() {
        super.onCreate()
        startForegroundNotification()

        wsClient = AurenOverlayWsClient(
            context = this,
            wsUrl = "ws://127.0.0.1:8766",
            onGrabFrameRequested = {
                if (::cameraStreamer.isInitialized) cameraStreamer.requestImmediateFrame()
            }
        )
        wsClient.start()

        cameraStreamer = AurenCameraStreamer(
            context = this,
            lifecycleOwner = this,
            onJpegReady = { jpegBytes -> wsClient.sendJpegFrame(jpegBytes) }
        )
        cameraStreamer.start()

        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        val density = resources.displayMetrics.density

        params = WindowManager.LayoutParams(
            (352 * density).toInt(),
            (515 * density).toInt(),
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            else WindowManager.LayoutParams.TYPE_PHONE,
            WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = (16 * density).toInt()
            y = (90 * density).toInt()
        }

        container = FrameLayout(this)
        podBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = GradientDrawable().apply {
                setColor(0xF20C0E14.toInt())
                cornerRadius = 26 * density
                setStroke((2 * density).toInt(), 0xFFFFD54F.toInt())
            }
            setPadding((6 * density).toInt(), (6 * density).toInt(), (6 * density).toInt(), (6 * density).toInt())
        }

        val topBar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.END
        }
        val flipBtn = Button(this).apply {
            text = "FLIP"
            textSize = 10f
            setTextColor(0xFFA5D6A7.toInt())
            setBackgroundColor(0xFF1A1710.toInt())
            setOnClickListener {
                val isFront = cameraStreamer.flipCamera()
                text = if (isFront) "FRONT" else "BACK"
            }
        }
        val camBtn = Button(this).apply {
            text = "SNAP"
            textSize = 10f
            setTextColor(0xFF80D8FF.toInt())
            setBackgroundColor(0xFF1A1710.toInt())
            setOnClickListener { cameraStreamer.requestImmediateFrame() }
        }
        val estopBtn = Button(this).apply {
            text = "E-STOP"
            textSize = 10f
            setTextColor(0xFFFFFFFF.toInt())
            setBackgroundColor(0xFFD32F2F.toInt())
            setOnClickListener { wsClient.sendManualEstop() }
        }
        val minBtn = Button(this).apply {
            text = "Bubble"
            textSize = 10f
            setTextColor(0xFFFFD54F.toInt())
            setBackgroundColor(0xFF1A1710.toInt())
            setOnClickListener { toggleMode(false) }
        }
        val closeBtn = Button(this).apply {
            text = "X"
            textSize = 10f
            setTextColor(0xFFFF8A80.toInt())
            setBackgroundColor(0xFF1A1710.toInt())
            setOnClickListener { stopSelf() }
        }
        topBar.addView(flipBtn); topBar.addView(camBtn); topBar.addView(estopBtn); topBar.addView(minBtn); topBar.addView(closeBtn)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mediaPlaybackRequiresUserGesture = false
            settings.cacheMode = WebSettings.LOAD_DEFAULT
            webViewClient = WebViewClient()
            webChromeClient = object : WebChromeClient() {
                override fun onPermissionRequest(request: PermissionRequest) {
                    request.grant(request.resources)
                }
            }
            loadUrl("http://127.0.0.1:8765")
        }

        podBox.addView(topBar)
        podBox.addView(webView, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.MATCH_PARENT
        ))

        bubbleBtn = Button(this).apply {
            text = "AUREN"
            textSize = 11f
            visibility = View.GONE
            setTextColor(0xFF12100B.toInt())
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(0xFFFFD54F.toInt())
                setStroke((2 * density).toInt(), 0xFFFFFFFF.toInt())
            }
            setOnClickListener { toggleMode(true) }
        }

        attachDrag(topBar)
        attachDrag(bubbleBtn)
        container.addView(podBox)
        container.addView(bubbleBtn, FrameLayout.LayoutParams((72 * density).toInt(), (72 * density).toInt()))
        wm.addView(container, params)
    }

    private fun toggleMode(showPod: Boolean) {
        expanded = showPod
        val density = resources.displayMetrics.density
        if (showPod) {
            podBox.visibility = View.VISIBLE
            bubbleBtn.visibility = View.GONE
            params.width = (352 * density).toInt()
            params.height = (515 * density).toInt()
            params.flags = WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
        } else {
            podBox.visibility = View.GONE
            bubbleBtn.visibility = View.VISIBLE
            params.width = (74 * density).toInt()
            params.height = (74 * density).toInt()
            params.flags = WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
        }
        wm.updateViewLayout(container, params)
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun attachDrag(view: View) {
        var initX = 0; var initY = 0; var touchX = 0f; var touchY = 0f
        view.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    initX = params.x; initY = params.y
                    touchX = event.rawX; touchY = event.rawY
                    false
                }
                MotionEvent.ACTION_MOVE -> {
                    params.x = initX + (event.rawX - touchX).toInt()
                    params.y = initY + (event.rawY - touchY).toInt()
                    wm.updateViewLayout(container, params)
                    true
                }
                else -> false
            }
        }
    }

    private fun startForegroundNotification() {
        val chId = "auren_overlay_ch"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(chId, "Auren Floating Overlay", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
        }
        val notif = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, chId).setContentTitle("Auren Overlay v13.2.0 Active").setContentText("Mac ADB bridge: HUD 8765, WebSocket 8766").setSmallIcon(android.R.drawable.ic_btn_speak_now).build()
        } else Notification()
        startForeground(130200, notif)
    }

    override fun onDestroy() {
        if (::cameraStreamer.isInitialized) cameraStreamer.stop()
        if (::wsClient.isInitialized) wsClient.stop()
        if (::container.isInitialized) wm.removeView(container)
        super.onDestroy()
    }
}
