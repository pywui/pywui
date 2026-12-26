package pywui.microphone

import android.media.MediaRecorder
import android.os.Build
import android.os.SystemClock
import java.io.File
import kotlin.math.log10
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

/** `pywui.microphone` */
class MicrophonePlugin : Plugin() {
  private var recorder: MediaRecorder? = null
  private var file: File? = null
  private var started = 0L

  @Command
  fun start(call: Call) {
    if (!requestPermissions("android.permission.RECORD_AUDIO")) throw PluginException("denied")
    synchronized(this) {
      if (recorder != null) throw PluginException("running")
      val target = File(call.string("path"))
      val new = if (Build.VERSION.SDK_INT >= 31) {
        MediaRecorder(context)
      } else {
        @Suppress("DEPRECATION") MediaRecorder()
      }
      try {
        new.setAudioSource(MediaRecorder.AudioSource.MIC)
        new.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
        new.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
        new.setAudioSamplingRate(44_100)
        new.setAudioEncodingBitRate(96_000)
        new.setOutputFile(target.path)
        new.prepare()
        new.start()
      } catch (e: Exception) {
        new.release()
        throw e
      }
      recorder = new
      file = target
      started = SystemClock.elapsedRealtime()
    }
  }

  @Command
  @Synchronized
  fun stop(): Double {
    val running = recorder ?: return 0.0
    recorder = null
    val length = (SystemClock.elapsedRealtime() - started) / 1000.0
    try {
      running.stop()
    } catch (e: RuntimeException) { // nothing was recorded yet: the file is not one
      file?.delete()
      return 0.0
    } finally {
      running.release()
    }
    return length
  }

  /** The loudest since the last call; 60 dB under the maximum is a silence. */
  @Command
  @Synchronized
  fun level(): Double {
    val loudest = recorder?.maxAmplitude ?: 0
    if (loudest == 0) return 0.0
    return (1 + log10(loudest / 32767.0) * 20 / 60).coerceIn(0.0, 1.0)
  }
}
