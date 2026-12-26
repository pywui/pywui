package pywui.go

import android.app.Activity
import android.content.Intent
import android.os.Build
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

class GoPlugin : Plugin() {
  @Command
  fun model() = Build.MODEL

  /** Whether the app can reach the computer: since Android 17, the user has to agree. */
  @Command
  fun allowNetwork() =
    Build.VERSION.SDK_INT < 37 || requestPermissions("android.permission.ACCESS_LOCAL_NETWORK")

  /** The text of the QR code that the user scans; null if they gave up. */
  @Command
  fun scan(): String? {
    if (!requestPermissions("android.permission.CAMERA")) {
      throw PluginException("Allow the camera in the settings of Pywui Go, or enter the address.")
    }
    return startForResult(Intent(activity, ScannerActivity::class.java)).data?.getStringExtra("text")
  }

  /** The address the app was opened with (`pywui-go://...`), once. */
  @Command
  fun link(): String? {
    val link = activity.intent?.dataString
    activity.intent?.data = null
    return link
  }

  /** Python starts only once in a process: start another one. */
  @Command
  fun restart() {
    val activity = activity
    activity.runOnUiThread {
      activity.startActivity(
        Intent(activity, activity.javaClass)
          .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
      )
      Runtime.getRuntime().exit(0)
    }
  }

  /** The error screen of `android dev`, here in the release of Pywui Go too. */
  @Command
  fun fail(call: Call) {
    val activity = activity
    val message = call.string("message")
    // internal to the host of Pywui: not visible from here in Kotlin
    val show = Class.forName("pywui.RedScreenKt")
      .getMethod("showRedScreen", Activity::class.java, String::class.java)
    activity.runOnUiThread { show.invoke(null, activity, message) }
  }
}
