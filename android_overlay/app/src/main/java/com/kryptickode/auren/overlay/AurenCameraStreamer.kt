package com.kryptickode.auren.overlay

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.util.Size
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import androidx.lifecycle.LifecycleOwner
import java.io.ByteArrayOutputStream
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

class AurenCameraStreamer(
    private val context: Context,
    private val lifecycleOwner: LifecycleOwner,
    private val onJpegReady: (ByteArray) -> Unit
) {
    private val executor = Executors.newSingleThreadExecutor()
    private val grabRequested = AtomicBoolean(false)
    private var lastStreamMs = 0L
    private var provider: ProcessCameraProvider? = null

    fun requestImmediateFrame() {
        grabRequested.set(true)
    }

    fun start() {
        if (ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            return
        }
        val future = ProcessCameraProvider.getInstance(context)
        future.addListener({
            try {
                val cameraProvider = future.get()
                provider = cameraProvider

                val analysis = ImageAnalysis.Builder()
                    .setTargetResolution(Size(320, 240))
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                    .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                    .build()

                analysis.setAnalyzer(executor) { imageProxy ->
                    processFrame(imageProxy)
                }

                cameraProvider.unbindAll()
                cameraProvider.bindToLifecycle(
                    lifecycleOwner,
                    CameraSelector.DEFAULT_BACK_CAMERA,
                    analysis
                )
            } catch (_: Exception) {}
        }, ContextCompat.getMainExecutor(context))
    }

    private fun processFrame(image: ImageProxy) {
        try {
            val now = System.currentTimeMillis()
            val forced = grabRequested.getAndSet(false)
            // Stream at ~2 FPS background heartbeat or immediately on grab_frame command
            if (!forced && (now - lastStreamMs) < 500L) return
            lastStreamMs = now

            val bitmap = image.toBitmap()
            val out = ByteArrayOutputStream()
            bitmap.compress(Bitmap.CompressFormat.JPEG, 65, out)
            bitmap.recycle()
            onJpegReady(out.toByteArray())
        } catch (_: Exception) {
        } finally {
            image.close()
        }
    }

    fun stop() {
        try {
            provider?.unbindAll()
        } catch (_: Exception) {}
        executor.shutdown()
    }
}
