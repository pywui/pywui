package com.example.videodownloader

import android.content.ContentValues
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import java.io.File
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

/** The Downloads of Android, that Python cannot write in. */
class MediaPlugin : Plugin() {
  /** Move a file of the app to the Downloads that the user sees; returns its address. */
  @Command
  fun publish(call: Call): String {
    val file = File(call.string("path"))
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
      throw PluginException("saving to Downloads needs Android 10")
    }
    val resolver = context.contentResolver
    val values = ContentValues().apply {
      put(MediaStore.Downloads.DISPLAY_NAME, file.name)
      put(MediaStore.Downloads.MIME_TYPE, call.string("mime"))
      put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)
      put(MediaStore.Downloads.IS_PENDING, 1)
    }
    val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)!!
    try {
      resolver.openOutputStream(uri)!!.use { out -> file.inputStream().use { it.copyTo(out) } }
    } catch (e: Exception) {
      resolver.delete(uri, null, null)
      throw e
    }
    resolver.update(uri, ContentValues().apply { put(MediaStore.Downloads.IS_PENDING, 0) }, null, null)
    file.delete()
    return uri.toString()
  }

  /** Show a published file in the user's player. */
  @Command
  fun open(call: Call) {
    val intent = Intent(Intent.ACTION_VIEW)
      .setDataAndType(Uri.parse(call.string("uri")), call.string("mime"))
      .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    onMain { activity.startActivity(intent) }
  }
}
