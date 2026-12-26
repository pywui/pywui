package pywui.links

import android.content.Intent
import pywui.Call
import pywui.Command
import pywui.Plugin

private const val SEEN = "pywui.links.seen"

/** `pywui.links`: not by the plugin of Tauri, that may miss the link that starts the app. */
class LinksPlugin : Plugin() {
  private var listener: Call? = null

  /** Sends the link that the app was opened with, then the next ones. */
  @Command
  fun opened(call: Call) = onMain {
    listener = call
    send(activity.intent)
  }

  override fun onNewIntent(intent: Intent) = send(intent)

  /** The window was closed, and a link made another. */
  override fun onResume() = send(activity.intent)

  private fun send(intent: Intent?) {
    // once: the activity keeps its intent
    if (intent?.action != Intent.ACTION_VIEW || intent.hasExtra(SEEN)) return
    // reopened from the recent apps: the link was for another day
    if (intent.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY != 0) return
    val link = intent.dataString ?: return
    val call = listener ?: return
    intent.putExtra(SEEN, true)
    call.send(link)
  }
}
