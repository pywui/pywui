package pywui.files

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.ContentValues
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.provider.MediaStore.Downloads
import android.provider.OpenableColumns
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts.PickVisualMedia
import java.io.File
import java.io.FileNotFoundException
import java.io.IOException
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

/** `pywui.files`: what the user chooses, and the Downloads: it needs no permission. */
class FilesPlugin : Plugin() {
  /** Copies in `folder` of what the user chooses; none if they gave up. */
  @Command
  fun pick(call: Call): List<String> {
    val kind = call.string("kind")
    val intent = if (kind == "any") {
      Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
    } else {
      // the gallery of the system, or the closest that the phone has
      val media = if (kind == "image") PickVisualMedia.ImageOnly else PickVisualMedia.VideoOnly
      PickVisualMedia().createIntent(context, PickVisualMediaRequest(media))
    }
    if (call.boolean("multiple")) {
      intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
      if (intent.action == MediaStore.ACTION_PICK_IMAGES) {
        intent.putExtra(MediaStore.EXTRA_PICK_IMAGES_MAX, MediaStore.getPickImagesMaxLimit())
      }
    }
    val result = try {
      startForResult(intent)
    } catch (e: ActivityNotFoundException) {
      throw PluginException("no app to choose a file")
    }
    val data = result.data?.takeIf { result.resultCode == Activity.RESULT_OK } ?: return emptyList()
    val chosen = data.clipData?.let { clip -> List(clip.itemCount) { clip.getItemAt(it).uri } }
      ?: listOfNotNull(data.data)
    return chosen.mapIndexed { number, uri ->
      // two files may have the same name
      val copy = File(call.string("folder"), "$number").apply { mkdirs() }.resolve(nameOf(uri))
      val input = context.contentResolver.openInputStream(uri)
        ?: throw PluginException("this file cannot be read")
      input.use { from -> copy.outputStream().use { from.copyTo(it) } }
      copy.path
    }
  }

  /** The name of a chosen file, that another app gives: never a path. */
  private fun nameOf(uri: Uri): String {
    val name = context.contentResolver
      .query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
      ?.use { if (it.moveToFirst()) it.getString(0) else null }
    return name?.replace(Regex("[/\\\\\\x00-\\x1f]"), "_")?.takeUnless { it.isBlank() || it == "." || it == ".." }
      ?: "file"
  }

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
