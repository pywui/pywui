package pywui.files

import android.content.ActivityNotFoundException
import android.content.ContentValues
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore.Downloads
import java.io.File
import java.io.FileNotFoundException
import java.io.IOException
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

/** `pywui.files`: the Downloads that the user sees, that needs no permission. */
class FilesPlugin : Plugin() {
  /** Copy a file of the app there; returns its address. Android adds a number to a name in use. */
  @Command
  fun save(call: Call): String {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
      throw PluginException("saving to Downloads needs Android 10: use `device.share()`")
    }
    val source = File(call.string("path"))
    if (!source.isFile) throw PluginException("no file $source")
    val files = context.contentResolver
    val values = ContentValues().apply {
      put(Downloads.DISPLAY_NAME, call.string("name"))
      put(Downloads.MIME_TYPE, call.string("mime"))
      put(Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)
      put(Downloads.IS_PENDING, 1) // hidden until it is whole
    }
    val uri = files.insert(Downloads.EXTERNAL_CONTENT_URI, values)
      ?: throw PluginException("Android did not make the file")
    try {
      val out = files.openOutputStream(uri) ?: throw IOException("Android did not open the file")
      out.use { source.inputStream().use { input -> input.copyTo(it) } }
      files.update(uri, ContentValues().apply { put(Downloads.IS_PENDING, 0) }, null, null)
    } catch (e: Exception) {
      files.delete(uri, null, null)
      throw e
    }
    return uri.toString()
  }

  /** Open a saved file in the app that the user has for it. */
  @Command
  fun show(call: Call) {
    val uri = Uri.parse(call.string("uri"))
    try {
      context.contentResolver.openFileDescriptor(uri, "r")!!.close()
    } catch (e: Exception) {
      // after a removal, the address is the one of nobody
      if (e is FileNotFoundException || e is SecurityException) throw PluginException("removed")
      throw e
    }
    val intent = Intent(Intent.ACTION_VIEW)
      .setDataAndType(uri, context.contentResolver.getType(uri))
      .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    onMain {
      try {
        activity.startActivity(intent)
      } catch (e: ActivityNotFoundException) {
        throw PluginException("no app opens this file")
      }
    }
  }
}
