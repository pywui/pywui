package pywui.share_target

import android.content.ContentResolver
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import android.util.Log
import androidx.activity.ComponentActivity
import java.io.File
import kotlin.concurrent.thread
import pywui.Call
import pywui.Command
import pywui.Plugin

private const val SEEN = "pywui.share_target.seen"

/** `pywui.share_target` */
class ShareTargetPlugin : Plugin() {
  private var listener: Call? = null

  /** Sends what the app was opened with, then what comes next. */
  @Command
  fun received(call: Call) = onMain {
    listener = call
    call.onClose { if (listener === call) listener = null }
    send(activity.intent)
  }

  override fun onNewIntent(intent: Intent) = send(intent, running = true)

  /** The window was closed, and the share sheet made another. */
  override fun onResume() = send(activity.intent)

  private fun send(intent: Intent?, running: Boolean = false) {
    if (intent?.action != Intent.ACTION_SEND && intent?.action != Intent.ACTION_SEND_MULTIPLE) return
    if (intent.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY != 0) return
    val call = listener ?: return
    if (!isNew(intent, running)) return
    val files = files(intent)
    val text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString()
    val title = intent.getStringExtra(Intent.EXTRA_SUBJECT) ?: intent.getStringExtra(Intent.EXTRA_TITLE)
    val app = context
    thread(name = "pywui share") { // a video takes a while
      val copies = copy(app, files)
      if (copies.isNotEmpty() || text != null) {
        call.send(mapOf("files" to copies, "text" to text, "title" to title))
      }
    }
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

  @Suppress("DEPRECATION") // the other form is only in Android 13
  private fun files(intent: Intent): List<Uri> =
    if (intent.action == Intent.ACTION_SEND) {
      listOfNotNull(intent.getParcelableExtra(Intent.EXTRA_STREAM))
    } else {
      intent.getParcelableArrayListExtra<Uri>(Intent.EXTRA_STREAM).orEmpty()
    }

  private fun copy(app: Context, files: List<Uri>): List<String> {
    val folder = File(app.cacheDir, "received/${System.nanoTime()}")
    return files.mapIndexedNotNull { number, uri ->
      // another app must not make this one read its own private files
      val ours = uri.authority.orEmpty().startsWith(app.packageName)
      if (uri.scheme != ContentResolver.SCHEME_CONTENT || ours) return@mapIndexedNotNull null
      try {
        // two files may have the same name
        val target = File(folder, "$number").apply { mkdirs() }.resolve(nameOf(app, uri))
        app.contentResolver.openInputStream(uri)!!.use { from ->
          target.outputStream().use { from.copyTo(it) }
        }
        target.path
      } catch (e: Exception) {
        Log.w("pywui", "a shared file cannot be read", e)
        null
      }
    }
  }

  /** The name that the other app gives: never a path. */
  private fun nameOf(app: Context, uri: Uri): String {
    val name = app.contentResolver
      .query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
      ?.use { if (it.moveToFirst()) it.getString(0) else null }
    return name?.replace(Regex("[/\\\\\\x00-\\x1f]"), "_")?.takeUnless { it.isBlank() || it == "." || it == ".." }
      ?: "file"
  }
}
