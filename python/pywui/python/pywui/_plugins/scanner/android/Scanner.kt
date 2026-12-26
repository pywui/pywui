package pywui.scanner

import android.app.Activity
import android.content.Intent
import com.google.zxing.BarcodeFormat
import com.google.zxing.BarcodeFormat.*
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException

internal val KINDS = mapOf(
  "qr" to QR_CODE,
  "aztec" to AZTEC,
  "datamatrix" to DATA_MATRIX,
  "pdf417" to PDF_417,
  "ean13" to EAN_13,
  "ean8" to EAN_8,
  "upce" to UPC_E,
  "code39" to CODE_39,
  "code93" to CODE_93,
  "code128" to CODE_128,
  "itf" to ITF,
)

/** `pywui.scanner` */
class ScannerPlugin : Plugin() {
  /** The code that the user scans; null if they gave up. */
  @Command
  fun scan(call: Call): Map<String, String>? {
    if (!requestPermissions("android.permission.CAMERA")) throw PluginException("denied")
    val result = startForResult(
      Intent(activity, ScannerActivity::class.java)
        .putExtra("hint", call.string("hint"))
        .putExtra("kinds", call.strings("kinds").toTypedArray())
    )
    val data = result.data?.takeIf { result.resultCode == Activity.RESULT_OK } ?: return null
    val text = data.getStringExtra("text")!!
    return when (val format = BarcodeFormat.valueOf(data.getStringExtra("format")!!)) {
      UPC_A -> mapOf("text" to "0$text", "kind" to "ean13") // as on an iPhone
      else -> mapOf("text" to text, "kind" to KINDS.entries.first { it.value == format }.key)
    }
  }
}
