import UIKit
import WebKit

/// `pywui.splash`: a window over the one of the page. iOS shows the launch screen of
/// `Info.plist` until the app is launched; this one goes on with the same picture, and then
/// Python says when it changes and leaves. In every app: nothing is shown without
/// `[plugins.splash]`.
final class SplashPlugin: Plugin {
  private var window: UIWindow?
  private var screen: SplashScreen? { window?.rootViewController as? SplashScreen }

  /// What `pywui ios` wrote from `app.toml`.
  private let settings = Bundle.main.infoDictionary?["PywuiSplash"] as? [String: String]

  override func setup() {
    // everything that it shows: `[plugins.splash]`, and `visible`, `text`, `progress`
    command("draw") { [unowned self] call in
      guard try call.bool("visible") else {
        hide()
        return nil
      }
      if window == nil { show(call.args) }
      screen?.say(try call.string("text"), call.args["progress"] as? Double)
      return nil
    }

    // returns once the page is drawn
    command("page_ready") { _ in
      while await !Self.pageReady() { try await Task.sleep(nanoseconds: 40_000_000) }
      try await Task.sleep(nanoseconds: 50_000_000)  // the frame that has it
      return nil
    }
  }

  override func onLaunch() {
    // when Python could not start, the window of the app is its error (`RedScreen.swift`)
    let delegate = UIApplication.shared.delegate.map { String(describing: type(of: $0)) }
    guard settings != nil, delegate != "FailureDelegate" else { return }
    show([:])
    screen?.say(settings?["text"] ?? "", nil)
  }

  private func show(_ args: [String: Any]) {
    let scene = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first
    let new = scene.map(UIWindow.init(windowScene:)) ?? UIWindow(frame: UIScreen.main.bounds)
    new.windowLevel = .normal + 1
    // not the key window: the one of the page stays it
    let own = settings != nil
    func color(_ name: String) -> UIColor? { (args[name] as? String).flatMap(Self.color) }
    func image(_ name: String) -> UIImage? { (args[name] as? String).flatMap(UIImage.init(contentsOfFile:)) }
    let dark = UITraitCollection.current.userInterfaceStyle == .dark
    new.rootViewController = SplashScreen(
      background: (own ? UIColor(named: "PywuiSplashBackground") : color(dark ? "background_dark" : "background"))
        ?? .systemBackground,
      image: own ? UIImage(named: "PywuiSplash") : image(dark ? "image_dark" : "image"),
      color: own ? settings?["color"].flatMap(Self.color) : color("color"))
    new.isHidden = false
    window = new
  }

  private func hide() {
    guard let old = window else { return }
    window = nil
    old.isUserInteractionEnabled = false
    UIView.animate(withDuration: 0.16, animations: { old.alpha = 0 }) { _ in old.isHidden = true }
  }

  /// `seen` in `_page_splash.py`: loaded, and something to see; or empty for 3 s.
  private static let ready = """
    (() => {
      const { body, readyState } = document;
      if (window.__pywuiGone || location.href === "about:blank" || readyState !== "complete" || !body) return false;
      window.__pywuiLoaded ||= Date.now();
      return !!body.innerText.trim() || Date.now() - window.__pywuiLoaded > 3000 ||
        [...body.querySelectorAll("img, svg, canvas, video, input, button, iframe")]
          .some((e) => e.getBoundingClientRect().height > 0);
    })()
    """

  private static func pageReady() async -> Bool {
    guard let page = UIApplication.shared.windows.lazy.compactMap(page).first else { return false }
    return await withCheckedContinuation { done in
      page.evaluateJavaScript(ready) { value, _ in done.resume(returning: value as? Bool ?? false) }
    }
  }

  private static func page(_ view: UIView) -> WKWebView? {
    (view as? WKWebView) ?? view.subviews.lazy.compactMap(page).first
  }

  /// `#rrggbb`, checked before.
  private static func color(_ hex: String) -> UIColor? {
    guard hex.count == 7, let value = Int(hex.dropFirst(), radix: 16) else { return nil }
    func part(_ shift: Int) -> CGFloat { CGFloat(value >> shift & 0xff) / 255 }
    return UIColor(red: part(16), green: part(8), blue: part(0), alpha: 1)
  }
}

private final class SplashScreen: UIViewController {
  private let background: UIColor
  private let image: UIImage?
  private let color: UIColor?
  private let text = UILabel()
  private let track = UIView()
  private let bar = UIView()
  private var progress: Double?
  private var moves = false

  init(background: UIColor, image: UIImage?, color: UIColor?) {
    (self.background, self.image, self.color) = (background, image, color)
    super.init(nibName: nil, bundle: nil)
  }

  required init?(coder _: NSCoder) { nil }

  private var isDark: Bool {
    var (red, green, blue): (CGFloat, CGFloat, CGFloat) = (0, 0, 0)
    background.resolvedColor(with: traitCollection).getRed(&red, green: &green, blue: &blue, alpha: nil)
    return 0.299 * red + 0.587 * green + 0.114 * blue < 0.5
  }

  override var preferredStatusBarStyle: UIStatusBarStyle { isDark ? .lightContent : .darkContent }

  override func viewDidLoad() {
    view.backgroundColor = background
    let ink = isDark ? UIColor.white : UIColor(red: 0x17 / 255, green: 0x19 / 255, blue: 0x1C / 255, alpha: 1)
    let picture = UIImageView(image: image)
    picture.contentMode = .scaleAspectFit
    text.font = .systemFont(ofSize: 15)
    text.textColor = ink
    text.textAlignment = .center
    text.numberOfLines = 0
    text.accessibilityTraits = .updatesFrequently
    track.backgroundColor = ink.withAlphaComponent(0.15)
    track.layer.cornerRadius = 1.5
    track.clipsToBounds = true
    bar.backgroundColor = color ?? ink
    track.addSubview(bar)
    for part in [picture, text, track] {
      part.translatesAutoresizingMaskIntoConstraints = false
      view.addSubview(part)
    }
    NSLayoutConstraint.activate([
      picture.centerXAnchor.constraint(equalTo: view.centerXAnchor),
      picture.centerYAnchor.constraint(equalTo: view.centerYAnchor),
      picture.widthAnchor.constraint(equalToConstant: 112),
      picture.heightAnchor.constraint(equalToConstant: 112),
      text.topAnchor.constraint(equalTo: view.centerYAnchor, constant: 88),
      text.centerXAnchor.constraint(equalTo: view.centerXAnchor),
      text.widthAnchor.constraint(lessThanOrEqualTo: view.widthAnchor, constant: -64),
      text.heightAnchor.constraint(greaterThanOrEqualToConstant: 21),
      track.topAnchor.constraint(equalTo: text.bottomAnchor, constant: 18),
      track.centerXAnchor.constraint(equalTo: view.centerXAnchor),
      track.widthAnchor.constraint(equalToConstant: 168),
      track.heightAnchor.constraint(equalToConstant: 3),
    ])
  }

  /// `progress`: 0 to 1; nil: a part of the bar goes along.
  func say(_ what: String, _ progress: Double?) {
    loadViewIfNeeded()
    text.text = what
    track.isHidden = what.isEmpty && progress == nil
    if let progress {
      if moves { bar.layer.removeAllAnimations() }
      if self.progress == nil { bar.frame = CGRect(x: 0, y: 0, width: 0, height: 3) }
      moves = false
      UIView.animate(withDuration: 0.2) { self.bar.frame = CGRect(x: 0, y: 0, width: 168 * progress, height: 3) }
    } else if !moves {
      moves = true
      bar.layer.removeAllAnimations()
      bar.frame = CGRect(x: -68, y: 0, width: 68, height: 3)
      UIView.animate(withDuration: 1.2, delay: 0, options: [.repeat, .curveEaseInOut]) {
        self.bar.frame.origin.x = 168
      }
    }
    self.progress = progress
  }
}
