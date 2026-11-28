package com.kryptickode.auren.overlay

import android.Manifest
import android.app.Activity
import android.content.ComponentName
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
            text = "AUREN 3D SYSTEM OVERLAY (v5.4.0)"
            textSize = 20f
            setTextColor(0xFFFFD54F.toInt())
        }
        val info = TextView(this).apply {
            text = "\n1. Grant 'Display over other apps' + Mic/Camera.\n2. Tap Launch Floating Auren to auto-boot the Termux server and float Auren over any app."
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
            Manifest.permission.CAMERA,
            "com.termux.permission.RUN_COMMAND"
        )
        if (perms.any { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }) {
            requestPermissions(perms, 101)
        }
    }

    private fun autoBootTermuxServer() {
        try {
            val intent = Intent("com.termux.RUN_COMMAND").apply {
                component = ComponentName("com.termux", "com.termux.app.RunCommandService")
                putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/usr/bin/bash")
                putExtra(
                    "com.termux.RUN_COMMAND_ARGUMENTS",
                    arrayOf("-lc", "cd ~/a1b2c3 && pgrep -f auren_unified || nohup python3 -u auren_unified.py --server --no-voice --no-vision > auren_server.log 2>&1 &")
                )
                putExtra("com.termux.RUN_COMMAND_BACKGROUND", true)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(intent) else startService(intent)
        } catch (_: Exception) {}
    }

    private fun launchOverlay() {
        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            return
        }
        autoBootTermuxServer()
        Handler(Looper.getMainLooper()).postDelayed({
            val svc = Intent(this, AurenOverlayService::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) startForegroundService(svc) else startService(svc)
            moveTaskToBack(true)
        }, 1200)
    }
}
