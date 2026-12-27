package pywui.host

import android.content.pm.ActivityInfo
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import java.io.File
import org.json.JSONObject
import pywui.HostActivity

/** The bars of Android are those of the app that starts, else they follow the page. */
class MainActivity : HostActivity() {
  /** What `client.py` wrote for this start. Read once: `run` is then turned off. */
  private val session by lazy {
    try {
      JSONObject(File(filesDir, "go/session.json").readText()).takeIf { it.optBoolean("run") }
    } catch (_: Exception) {
      null // nothing was opened yet
    }
  }

  override val backgroundColor: String?
    get() = session?.optString("color")?.takeIf { COLOR.matches(it) }

  override val edgeToEdge get() = session?.optBoolean("edge_to_edge") ?: false

  /** `[tool.pywui.android]` of the project; its code may change them later. */
  override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    val app = session ?: return
    when (app.optString("orientation")) {
      "portrait" -> requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
      "landscape" -> requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
    }
    if (app.optBoolean("fullscreen")) setFullscreen(true)
  }

  override fun onWebViewCreate(webView: WebView) {
    super.onWebViewCreate(webView)
    if (backgroundColor != null) return
    if (!WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) return
    webView.addJavascriptInterface(PageColor(), "PywuiPageColor")
    WebViewCompat.addDocumentStartJavaScript(webView, FOLLOW_PAGE, setOf("*"))
  }

  private inner class PageColor {
    @JavascriptInterface
    fun changed(color: String) {
      if (COLOR.matches(color)) runOnUiThread { setBars(color) }
    }
  }
}

private val COLOR = Regex("#[0-9a-fA-F]{6}")

/** Sends the background of the page, now and when a class, a style or the dark mode changes it. */
private const val FOLLOW_PAGE = """
if (window === top) (() => {
  const context = Object.assign(document.createElement("canvas"), { width: 1, height: 1 })
    .getContext("2d", { willReadFrequently: true });
  let last;
  const send = () => {
    for (const element of [document.body, document.documentElement]) {
      if (!element) continue;
      context.clearRect(0, 0, 1, 1);
      context.fillStyle = getComputedStyle(element).backgroundColor;
      context.fillRect(0, 0, 1, 1);
      const [red, green, blue, alpha] = context.getImageData(0, 0, 1, 1).data;
      if (alpha < 255) continue;
      const color = "#" + [red, green, blue].map((v) => v.toString(16).padStart(2, "0")).join("");
      if (color !== last) PywuiPageColor.changed(last = color);
      return;
    }
  };
  const later = () => requestAnimationFrame(send);
  const watch = () => {
    const observer = new MutationObserver(later);
    for (const element of [document.documentElement, document.body])
      observer.observe(element, { attributes: true });
    observer.observe(document.head, { childList: true, subtree: true, characterData: true });
    document.addEventListener("transitionend", later);
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", later);
    send();
  };
  document.addEventListener("DOMContentLoaded", watch);
  addEventListener("load", send);
})();
"""
