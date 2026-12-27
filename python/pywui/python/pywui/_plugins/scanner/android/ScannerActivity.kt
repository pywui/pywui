package pywui.scanner

import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.FrameLayout
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.google.zxing.client.android.Intents
import com.journeyapps.barcodescanner.BarcodeView
import com.journeyapps.barcodescanner.DefaultDecoderFactory

/** The camera over the whole screen, bars included. Its result: the extras `text` and `format`. */
class ScannerActivity : ComponentActivity() {
  private lateinit var camera: BarcodeView

  private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

  override fun onCreate(savedInstanceState: Bundle?) {
    // the one of the manifest only keeps the app visible below: Android paints black bars on it
    setTheme(applicationInfo.theme)
    val bars = SystemBarStyle.dark(Color.TRANSPARENT) // white icons, on the picture
    enableEdgeToEdge(bars, bars)
    if (Build.VERSION.SDK_INT >= 29) window.isNavigationBarContrastEnforced = false
    super.onCreate(savedInstanceState)

    val formats = intent.getStringArrayExtra("kinds")!!.map { KINDS.getValue(it) }
    camera = BarcodeView(this).apply {
      marginFraction = 0.0 // the whole width is read, not only the square
      // mixed: some codes are light on dark
      decoderFactory =
        DefaultDecoderFactory(formats, null, null, Intents.Scan.MIXED_SCAN)
      decodeSingle {
        setResult(
          RESULT_OK,
          Intent().putExtra("text", it.text).putExtra("format", it.barcodeFormat.name),
        )
        finish()
      }
    }
    val close = text("\u2715", 20f).apply {
      gravity = Gravity.CENTER
      contentDescription = getString(android.R.string.cancel)
      accessibilityDelegate = object : View.AccessibilityDelegate() {
        override fun onInitializeAccessibilityNodeInfo(host: View, info: AccessibilityNodeInfo) {
          super.onInitializeAccessibilityNodeInfo(host, info)
          info.className = "android.widget.Button"
        }
      }
      setOnClickListener { finish() }
    }
    val controls = FrameLayout(this).apply {
      addView(close, FrameLayout.LayoutParams(dp(48), dp(48)).apply { marginStart = dp(4) })
      addView(text(intent.getStringExtra("hint")!!, 16f), centered(Gravity.BOTTOM, dp(32)))
    }
    ViewCompat.setOnApplyWindowInsetsListener(controls) { view, insets ->
      val room = insets.getInsets(
        WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout()
      )
      view.setPadding(room.left, room.top, room.right, room.bottom)
      insets
    }
    setContentView(
      FrameLayout(this).apply {
        setBackgroundColor(Color.BLACK)
        addView(camera, MATCH_PARENT, MATCH_PARENT)
        addView(Frame(context), MATCH_PARENT, MATCH_PARENT)
        addView(controls, MATCH_PARENT, MATCH_PARENT)
      }
    )
  }

  private fun text(value: String, size: Float) = TextView(this).apply {
    text = value
    textSize = size
    gravity = Gravity.CENTER
    setTextColor(Color.WHITE)
  }

  private fun centered(edge: Int, margin: Int) =
    FrameLayout.LayoutParams(WRAP_CONTENT, WRAP_CONTENT, edge or Gravity.CENTER_HORIZONTAL)
      .apply { setMargins(dp(16), margin, dp(16), margin) }

  override fun onResume() {
    super.onResume()
    camera.resume()
  }

  override fun onPause() {
    super.onPause()
    camera.pause()
  }
}

/** Darkens the picture around the square where the code goes. */
private class Frame(context: Context) : View(context) {
  private val density = resources.displayMetrics.density
  private val square = RectF()
  private val around = Path()
  private val shade = Paint().apply { color = Color.argb(130, 0, 0, 0) }
  private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
    color = Color.WHITE
    style = Paint.Style.STROKE
    strokeWidth = 2.5f * density
  }

  override fun onSizeChanged(width: Int, height: Int, oldWidth: Int, oldHeight: Int) {
    val half = minOf(width, height) * 0.34f
    square.set(width / 2f - half, height / 2f - half, width / 2f + half, height / 2f + half)
    around.reset()
    around.fillType = Path.FillType.EVEN_ODD
    around.addRect(0f, 0f, width.toFloat(), height.toFloat(), Path.Direction.CW)
    around.addRoundRect(square, 20 * density, 20 * density, Path.Direction.CW)
  }

  override fun onDraw(canvas: Canvas) {
    canvas.drawPath(around, shade)
    canvas.drawRoundRect(square, 20 * density, 20 * density, line)
  }
}
