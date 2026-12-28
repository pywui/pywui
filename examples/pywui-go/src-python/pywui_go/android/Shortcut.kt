package pywui.go

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.ShortcutInfo
import android.content.pm.ShortcutManager
import android.graphics.BitmapFactory
import android.graphics.drawable.Icon
import android.os.Build
import android.os.Bundle
import java.io.File
import java.lang.ref.WeakReference
import java.security.MessageDigest
import org.json.JSONObject

/** The project that runs in this process: its address, and its activity. */
private var running: Pair<String, WeakReference<Activity>>? = null

internal fun runs(address: String, activity: Activity) {
  running = Pair(address, WeakReference(activity))
}

/** Not when the user closed it: the process can stay without it. */
private fun isOpen(address: String): Boolean {
  val (open, activity) = running ?: return false
  return token(open) == token(address) && activity.get()?.isDestroyed == false
}

private const val ADDRESS = "address"
private const val NAME = "name"

private fun token(address: String) = address.substringAfter("/")

private fun manager(context: Context) =
  if (Build.VERSION.SDK_INT < 26) null
  else context.getSystemService(ShortcutManager::class.java)?.takeIf { it.isRequestPinShortcutSupported }

internal fun canPin(context: Context) = manager(context) != null

/** `icon`: a PNG, for the shape of the launcher; without one, the icon of Pywui Go. */
private fun shortcut(context: Context, name: String, address: String, icon: File): ShortcutInfo {
  // the launcher sees the identifier: not the token itself
  val id = MessageDigest.getInstance("SHA-256").digest(token(address).toByteArray())
    .take(8).joinToString("") { "%02x".format(it) }
  val bitmap = if (icon.isFile) BitmapFactory.decodeFile(icon.path) else null
  val open = Intent(Intent.ACTION_VIEW).setClass(context, ShortcutActivity::class.java)
    .putExtra(NAME, name).putExtra(ADDRESS, address)
  return ShortcutInfo.Builder(context, id)
    .setShortLabel(name)
    .setIcon(
      if (bitmap != null && Build.VERSION.SDK_INT >= 26) Icon.createWithAdaptiveBitmap(bitmap)
      else Icon.createWithResource(context, context.applicationInfo.icon)
    )
    .setIntent(open)
    .build()
}

/** Android asks the user, then adds it to the home screen. */
internal fun pin(context: Context, name: String, address: String, icon: File): Boolean {
  val manager = manager(context) ?: return false
  return Build.VERSION.SDK_INT >= 26 &&
    manager.requestPinShortcut(shortcut(context, name, address, icon), null)
}

/** The name, the icon or the address of the project changed. Nothing if it was not added. */
internal fun refresh(context: Context, name: String, address: String, icon: File) {
  manager(context)?.updateShortcuts(listOf(shortcut(context, name, address, icon)))
}

/**
 * A touch on the icon of a project. Not exported: only Android starts it, for a shortcut that
 * the user added. So the page opens the project at once, when it asks before for a link.
 */
class ShortcutActivity : Activity() {
  override fun onCreate(state: Bundle?) {
    super.onCreate(state)
    val address = intent.getStringExtra(ADDRESS) ?: ""
    val main = packageManager.getLaunchIntentForPackage(packageName)!!.setPackage(null)
    if (address.isNotEmpty() && !isOpen(address)) {
      // read by `client.shortcut()`, in the process that Pywui starts for the new activity
      val asked = JSONObject().put(NAME, intent.getStringExtra(NAME)).put(ADDRESS, address)
      File(filesDir, "go").apply { mkdirs() }.resolve("shortcut.json").writeText(asked.toString())
      main.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TASK)
    }
    startActivity(main.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    finish()
  }
}
