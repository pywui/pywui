package pywui.splash

import android.animation.ValueAnimator
import android.app.Activity
import android.app.Application
import android.content.ContentProvider
import android.content.ContentValues
import android.content.Context
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.webkit.WebView
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.core.graphics.ColorUtils
import androidx.core.view.WindowCompat
import org.json.JSONObject
import pywui.Call
import pywui.Command
import pywui.HostActivity
import pywui.Plugin

private const val SIZE = 112 // dp, as in `_splash.py` of the CLI: the system draws the first one
private const val BELOW = 88 // dp, from the middle to the text

/** `seen` in `_page_splash.py`: loaded, and something to see; or empty for 3 s. */
private const val PAGE_READY = """(() => {
  const { body, readyState } = document;
  if (window.__pywuiGone || location.href === "about:blank" || readyState !== "complete" || !body) return false;
  window.__pywuiLoaded ||= Date.now();
  return !!body.innerText.trim() || Date.now() - window.__pywuiLoaded > 3000 ||
    [...body.querySelectorAll("img, svg, canvas, video, input, button, iframe")]
      .some((e) => e.getBoundingClientRect().height > 0);
})()"""

/**
 * `pywui.splash`, in every app: Pywui Go runs those that use it. Nothing is shown without
 * `[plugins.splash]`. `Splash.start` shows it, then Python says when it changes
 * and leaves.
 */
class SplashPlugin : Plugin() {
  /** Everything that it shows: `[plugins.splash]`, and `visible`, `text`, `progress`. */
  @Command
  fun draw(call: Call) = onMain { Splash.draw(activity, call.args) }

  /** Returns once the page is drawn. */
  @Command
  fun page_ready() {
    while (onMain { page(activity.window.decorView) } == null || !ready()) Thread.sleep(40)
    // then the frame that has it; a hidden page draws none
    waitFor<Unit> { result ->
      Handler(Looper.getMainLooper()).postDelayed({ result.complete(Unit) }, 500)
      onMainLater {
        page(activity.window.decorView)?.postVisualStateCallback(0, object : WebView.VisualStateCallback() {
          override fun onComplete(id: Long) { result.complete(Unit) }
        })
      }
    }
  }

  private fun ready() = waitFor<Boolean> { result ->
    onMainLater {
      val page = page(activity.window.decorView)
      if (page == null) result.complete(false)
      else page.evaluateJavascript(PAGE_READY) { result.complete(it == "true") }
    }
  }

  private fun onMainLater(block: () -> Unit) = Handler(Looper.getMainLooper()).post(block)
}

private fun page(view: View): WebView? = when (view) {
  is WebView -> view
  is ViewGroup -> (0 until view.childCount).firstNotNullOfOrNull { page(view.getChildAt(it)) }
  else -> null
}

/** Created by Android before the activity, whatever `MainActivity` is. */
class SplashStart : ContentProvider() {
  override fun onCreate(): Boolean {
    (context?.applicationContext as? Application)?.registerActivityLifecycleCallbacks(
      object : Application.ActivityLifecycleCallbacks {
        private var started = false

        // its views are there, and nothing was drawn yet
        override fun onActivityStarted(activity: Activity) {
          if (started || activity !is HostActivity) return
          started = true
          Splash.start(activity)
        }

        override fun onActivityCreated(activity: Activity, state: Bundle?) {}
        override fun onActivityResumed(activity: Activity) {}
        override fun onActivityPaused(activity: Activity) {}
        override fun onActivityStopped(activity: Activity) {}
        override fun onActivitySaveInstanceState(activity: Activity, state: Bundle) {}
        override fun onActivityDestroyed(activity: Activity) {}
      })
    return true
  }

  override fun query(uri: Uri, p: Array<String>?, s: String?, a: Array<String>?, o: String?) = null
  override fun getType(uri: Uri) = null
  override fun insert(uri: Uri, values: ContentValues?) = null
  override fun delete(uri: Uri, s: String?, a: Array<String>?) = 0
  override fun update(uri: Uri, v: ContentValues?, s: String?, a: Array<String>?) = 0
}

/** On the main thread. */
internal object Splash {
  private var screen: Screen? = null
  private var asked = false

  /** What `pywui android` wrote from `app.toml`; null in Pywui Go, whose apps come later. */
  private fun settings(context: Context): Bundle? =
    context.packageManager.getApplicationInfo(context.packageName, PackageManager.GET_META_DATA)
      .metaData?.takeIf { it.containsKey("pywui.splash.background") }

  /** The one of the system goes on: the same picture, at the same place. */
  fun start(activity: Activity) {
    val settings = settings(activity)
    if (settings == null || asked) return
    // at once: the picture would fade out, then in
    if (Build.VERSION.SDK_INT >= 31) activity.splashScreen.setOnExitAnimationListener { it.remove() }
    show(activity, JSONObject()).say(settings.getString("pywui.splash.text")?.drop(1) ?: "", null)
  }

  fun draw(activity: Activity, args: JSONObject) {
    asked = true
    if (!args.getBoolean("visible")) return hide(activity)
    val progress = if (args.isNull("progress")) null else args.getDouble("progress").toFloat()
    (screen ?: show(activity, args)).say(args.getString("text"), progress)
  }

  private fun show(activity: Activity, args: JSONObject): Screen {
    val settings = settings(activity)
    val night = activity.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK ==
      Configuration.UI_MODE_NIGHT_YES
    fun arg(name: String) = args.optString(if (night) "${name}_dark" else name)
    val background = settings?.let { activity.getColor(it.getInt("pywui.splash.background")) }
      ?: Color.parseColor(arg("background"))
    val color = settings?.getString("pywui.splash.color")?.drop(1)
      ?: args.optString("color").takeIf { !args.isNull("color") }
    val made = Screen(activity, background, color?.takeIf { it.isNotEmpty() }?.let(Color::parseColor))
    val image = settings?.getInt("pywui.splash.image") ?: 0
    if (image != 0) made.image.setImageResource(image)
    else if (settings == null) made.image.setImageBitmap(BitmapFactory.decodeFile(arg("image")))
    val window = activity.window.decorView as ViewGroup
    window.addView(made, FrameLayout.LayoutParams(MATCH_PARENT, MATCH_PARENT))
    screen = made
    val light = ColorUtils.calculateLuminance(background) > 0.5
    WindowCompat.getInsetsController(activity.window, window).apply {
      isAppearanceLightStatusBars = light
      isAppearanceLightNavigationBars = light
    }
    // an error of Python at the start is shown in place of the page: it must be seen
    activity.findViewById<ViewGroup>(android.R.id.content)?.setOnHierarchyChangeListener(
      object : ViewGroup.OnHierarchyChangeListener {
        override fun onChildViewAdded(parent: View, child: View) {
          if (child is android.widget.ScrollView && page(child) == null) hide(activity)
        }

        override fun onChildViewRemoved(parent: View, child: View) {}
      })
    return made
  }

  private fun hide(activity: Activity) {
    val old = screen ?: return
    screen = null
    old.isClickable = false
    old.animate().alpha(0f).setDuration(160).withEndAction {
      (old.parent as? ViewGroup)?.removeView(old)
    }
    // the bars take the color of the page again
    activity.onConfigurationChanged(activity.resources.configuration)
  }
}

private class Screen(context: Context, background: Int, color: Int?) : FrameLayout(context) {
  private val density = resources.displayMetrics.density
  private val ink = if (ColorUtils.calculateLuminance(background) > 0.35) 0xFF17191C.toInt() else Color.WHITE
  val image = ImageView(context)
  private val text = TextView(context)
  private val bar = Bar(context, color ?: ink, ink and 0xFFFFFF or 0x26000000)
  private val below = LinearLayout(context)

  init {
    setBackgroundColor(background)
    isClickable = true // nothing goes to the page behind
    accessibilityLiveRegion = ACCESSIBILITY_LIVE_REGION_POLITE
    addView(image, LayoutParams(dp(SIZE), dp(SIZE), Gravity.CENTER))
    text.setTextColor(ink)
    text.textSize = 15f
    text.gravity = Gravity.CENTER
    below.orientation = LinearLayout.VERTICAL
    below.gravity = Gravity.CENTER_HORIZONTAL
    below.setPadding(dp(32), 0, dp(32), 0)
    below.addView(text, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT))
    below.addView(bar, LinearLayout.LayoutParams(dp(168), dp(3)).apply { topMargin = dp(18) })
    addView(below, LayoutParams(MATCH_PARENT, WRAP_CONTENT))
  }

  private fun dp(value: Int) = (value * density).toInt()

  override fun onLayout(changed: Boolean, left: Int, top: Int, right: Int, bottom: Int) {
    super.onLayout(changed, left, top, right, bottom)
    below.offsetTopAndBottom(height / 2 + dp(BELOW) - below.top)
  }

  fun say(what: String, progress: Float?) {
    if (text.text.toString() != what) text.text = what
    bar.visibility = if (what.isEmpty() && progress == null) INVISIBLE else VISIBLE
    bar.move(progress)
  }
}

private class Bar(context: Context, private val color: Int, private val track: Int) : View(context) {
  private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
  private var known = false
  private var at = 0f
  private var moves: ValueAnimator? = null

  /** `progress`: 0 to 1; null: a part of it goes along. */
  fun move(progress: Float?) {
    if (progress == null && !known && moves != null) return
    moves?.cancel()
    val from = if (known) at else 0f
    known = progress != null
    moves = (if (progress != null) ValueAnimator.ofFloat(from, progress) else ValueAnimator.ofFloat(0f, 1f)).apply {
      duration = if (known) 200 else 1200
      if (!known) repeatCount = ValueAnimator.INFINITE
      addUpdateListener {
        at = it.animatedValue as Float
        invalidate()
      }
      start()
    }
  }

  override fun onDetachedFromWindow() {
    super.onDetachedFromWindow()
    moves?.cancel()
  }

  override fun onDraw(canvas: Canvas) {
    val (w, h) = width.toFloat() to height.toFloat()
    paint.color = track
    canvas.drawRoundRect(0f, 0f, w, h, h / 2, h / 2, paint)
    paint.color = color
    val start = if (known) 0f else (at * 1.4f - 0.4f) * w
    val end = if (known) at * w else start + 0.4f * w
    if (end > 0) canvas.drawRoundRect(maxOf(start, 0f), 0f, minOf(end, w), h, h / 2, h / 2, paint)
  }
}
