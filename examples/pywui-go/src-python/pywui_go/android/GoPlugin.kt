package pywui.go

import android.app.Activity
import android.content.Intent
import android.os.Build
import java.io.File
import pywui.Call
import pywui.Command
import pywui.Plugin

class GoPlugin : Plugin() {
  @Command
  fun model() = Build.MODEL

  /** Whether the app can reach the computer: since Android 17, the user has to agree. */
  @Command
  fun allowNetwork() =
    Build.VERSION.SDK_INT < 37 || requestPermissions("android.permission.ACCESS_LOCAL_NETWORK")

  /** The address the app was opened with (`pywui-go://...`), once. */
  @Command
  fun link(): String? {
    val link = activity.intent?.dataString
    activity.intent?.data = null
    return link
  }

  /** Whether the launcher takes the icons of the projects: since Android 8. */
  @Command
  fun canPin() = canPin(context)

  @Command
  fun pin(call: Call) =
    pin(context, call.string("name"), call.string("address"), File(call.string("icon")))

  @Command
  fun refresh(call: Call) =
    refresh(context, call.string("name"), call.string("address"), File(call.string("icon")))

  /** The project at this address starts in this process. */
  @Command
  fun runs(call: Call) = runs(call.string("address"), activity)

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
