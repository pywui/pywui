package pywui

import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature

/**
 * Calls `changed` on the main thread with the background of the page, `#rrggbb`: once it is
 * there, then when a class, a style or the dark mode changes it.
 */
internal fun followPage(webView: WebView, changed: (String) -> Unit) {
  if (!WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) return
  webView.addJavascriptInterface(Page(webView, changed), "PywuiPage")
  WebViewCompat.addDocumentStartJavaScript(webView, SCRIPT, setOf("*"))
}

private class Page(private val webView: WebView, private val changed: (String) -> Unit) {
  private val format = Regex("#[0-9a-f]{6}")

  /** From any page or frame: it can only give a color. */
  @JavascriptInterface
  fun changed(color: String) {
    if (format.matches(color)) webView.post { changed.invoke(color) }
  }
}

private const val SCRIPT = """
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
      if (color !== last) PywuiPage.changed(last = color);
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
