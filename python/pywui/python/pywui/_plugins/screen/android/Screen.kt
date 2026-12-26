package pywui.screen

import android.content.pm.ActivityInfo
import pywui.Call
import pywui.Command
import pywui.HostActivity
import pywui.Plugin
import pywui.PluginException

/** `pywui.screen`: in every app, it needs no permission. */
class ScreenPlugin : Plugin() {
  private val host get() = activity as HostActivity

  /** `color`: `#rrggbb`, or null for the one of `app.toml`, else of the system. */
  @Command
  fun bars(call: Call) = onMain {
    host.setBars(if (call.args.isNull("color")) null else call.string("color"))
  }

  @Command
  fun fullscreen(call: Call) = onMain { host.setFullscreen(call.boolean("on")) }

  @Command
  fun orientation(call: Call) = onMain {
    host.requestedOrientation = when (val value = call.string("value")) {
      "auto" -> ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
      "portrait" -> ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
      "landscape" -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
      else -> throw PluginException("no orientation `$value`")
    }
  }
}
