package com.kryptickode.auren.overlay

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 80, 48, 48)
            setBackgroundColor(0xFF06070B.toInt())
        }
        val title = TextView(this).apply {
            text = "AUREN PHONE OVERLAY (v13.2.0)"
            textSize = 20f
            setTextColor(0xFFFFD54F.toInt())
        }
        val info = TextView(this).apply {
            text = "\n1. Start Auren and Ollama on the Mac.\n2. Connect USB and authorize debugging.\n3. The Mac setup script must forward phone ports 8765 and 8766.\n4. Grant Display over other apps, Camera, and Microphone.\n5. Tap Launch Floating Auren."
            textSize = 14f
            setTextColor(0xFFF5EDD6.toInt())
        }
        val btn = Button(this).apply {
            text = "LAUNCH FLOATING AUREN"
            setOnClickListener { launchOverlay() }
        }
        root.addView(title); root.addView(info); root.addView(btn)
        setContentView(root)

        val perms = arrayOf(
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.CAMERA
        )
        if (perms.any { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }) {
            requestPermissions(perms, 101)
        }
    }

    private fun launchOverlay() {
        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            return
        }
        Handler(Looper.getMainLooper()).postDelayed({
            val svc = Intent(this, AurenOverlayService::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(svc) else startService(svc)
            moveTaskToBack(true)
        }, 1200)
    }
}
