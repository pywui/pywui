package pywui.links

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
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

  override fun onNewIntent(intent: Intent) = send(intent, running = true)

  /** The window was closed, and a link made another. */
  override fun onResume() = send(activity.intent)

  private fun send(intent: Intent?, running: Boolean = false) {
    if (intent?.action != Intent.ACTION_VIEW) return
    // reopened from the recent apps: the link was for another day
    if (intent.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY != 0) return
    val link = intent.dataString ?: return
    val call = listener ?: return
    if (isNew(intent, running)) call.send(link)
  }

  /**
   * Once: the activity keeps its intent. When Android ended the app and makes it again, it gives
   * back the first one too; a new one, that comes at that moment, is marked as such.
   */
  private fun isNew(intent: Intent, running: Boolean): Boolean {
    if (intent.hasExtra(SEEN)) return false
    intent.putExtra(SEEN, true)
    val state = (activity as ComponentActivity).savedStateRegistry
    val again = state.consumeRestoredStateForKey(SEEN) != null
    if (state.getSavedStateProvider(SEEN) == null) {
      state.registerSavedStateProvider(SEEN) { Bundle() }
    }
    return running || !again || intent.flags and Intent.FLAG_ACTIVITY_BROUGHT_TO_FRONT != 0
  }
}
