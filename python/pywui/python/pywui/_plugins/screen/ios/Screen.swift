import ObjectiveC
import UIKit
import WebKit

/// `pywui.screen`: in every app, it needs no permission.
final class ScreenPlugin: Plugin {
  override func setup() {
    // iOS does not paint its bars: the page is behind them. Their text is white or black
    command("bars") { [unowned self] call in
      let color = try (call.args["color"] as? String).map(Self.color)
      let controller = try root
      controller.view.window?.backgroundColor = color
      for page in Self.pages(controller.view) {
        page.backgroundColor = color
        if #available(iOS 15, *) { page.underPageBackgroundColor = color }
      }
      let style: UIStatusBarStyle =
        color.map { Self.isDark($0) ? .lightContent : .darkContent } ?? .default
      let get: @convention(block) (AnyObject) -> Int = { _ in style.rawValue }
      Self.answer(#selector(getter: UIViewController.preferredStatusBarStyle), get, of: controller)
      controller.setNeedsStatusBarAppearanceUpdate()
      return nil
    }

    command("fullscreen") { [unowned self] call in
      let on = try call.bool("on")
      let controller = try root
      let get: @convention(block) (AnyObject) -> Bool = { _ in on }
      Self.answer(#selector(getter: UIViewController.prefersStatusBarHidden), get, of: controller)
      Self.answer(
        #selector(getter: UIViewController.prefersHomeIndicatorAutoHidden), get, of: controller)
      controller.setNeedsStatusBarAppearanceUpdate()
      controller.setNeedsUpdateOfHomeIndicatorAutoHidden()
      UIApplication.shared.isIdleTimerDisabled = on
      return nil
    }

    command("orientation") { [unowned self] call in
      let all: UIInterfaceOrientationMask =
        UIDevice.current.userInterfaceIdiom == .pad ? .all : .allButUpsideDown
      let value = try call.string("value")
      let masks = ["auto": all, "portrait": .portrait, "landscape": .landscape]
      guard let wanted = masks[value] else { throw PluginError("no orientation `\(value)`") }
      let controller = try root
      let window = controller.view.window
      // those of `Info.plist`: iOS never goes out of them
      let allowed = UIApplication.shared.supportedInterfaceOrientations(for: window)
      guard !wanted.isDisjoint(with: allowed) else {
        throw PluginError(
          "`orientation` in [tool.pywui.ios] does not allow \(value): remove it, and choose the "
            + "orientation of the start with set_orientation()")
      }
      let mask = wanted.intersection(allowed)
      let get: @convention(block) (AnyObject) -> UInt = { _ in mask.rawValue }
      Self.answer(
        #selector(getter: UIViewController.supportedInterfaceOrientations), get, of: controller)
      if #available(iOS 16, *) {
        controller.setNeedsUpdateOfSupportedInterfaceOrientations()
        // iOS keeps the side it has while it is allowed: `auto` turns back to how the phone is held
        let held = value == "auto" ? Self.held.intersection(mask) : mask
        window?.windowScene?.requestGeometryUpdate(
          .iOS(interfaceOrientations: held.isEmpty ? mask : held))
      } else {
        let side: UIInterfaceOrientation = value == "landscape" ? .landscapeRight : .portrait
        if value != "auto" { UIDevice.current.setValue(side.rawValue, forKey: "orientation") }
        UIViewController.attemptRotationToDeviceOrientation()
      }
      return nil
    }
  }

  /// How the user holds the phone; lying on a table, as if upright.
  private static var held: UIInterfaceOrientationMask {
    switch UIDevice.current.orientation {
    case .landscapeLeft: return .landscapeRight  // the sides of the phone, and of the page
    case .landscapeRight: return .landscapeLeft
    case .portraitUpsideDown: return .portraitUpsideDown
    default: return .portrait
    }
  }

  /// The controller of the page, that iOS asks: Tauri makes it.
  private var root: UIViewController {
    get throws {
      guard let root = try viewController.view.window?.rootViewController else {
        throw PluginError("the app is not open")
      }
      return root
    }
  }

  /// What `controller` answers to iOS for `property`, from now on.
  private static func answer(_ property: Selector, _ get: Any, of controller: UIViewController) {
    let type: AnyClass = object_getClass(controller)!
    // the types are those of the method that is replaced
    let types = class_getInstanceMethod(type, property).flatMap(method_getTypeEncoding)
    class_replaceMethod(type, property, imp_implementationWithBlock(get), types)
  }

  private static func pages(_ view: UIView) -> [WKWebView] {
    (view as? WKWebView).map { [$0] } ?? view.subviews.flatMap(pages)
  }

  /// `#rrggbb`, checked by Python.
  private static func color(_ hex: String) -> UIColor {
    let value = Int(hex.dropFirst(), radix: 16) ?? 0
    func part(_ shift: Int) -> CGFloat { CGFloat(value >> shift & 0xff) / 255 }
    return UIColor(red: part(16), green: part(8), blue: part(0), alpha: 1)
  }

  private static func isDark(_ color: UIColor) -> Bool {
    var (red, green, blue): (CGFloat, CGFloat, CGFloat) = (0, 0, 0)
    color.getRed(&red, green: &green, blue: &blue, alpha: nil)
    return 0.299 * red + 0.587 * green + 0.114 * blue < 0.5
  }
}
