import ObjectiveC
import UIKit

/// `pywui.share_target`: iOS opens the app with the file, like with a link.
final class ShareTargetPlugin: Plugin {
  private var listener: Call?
  private var waiting: [URL] = []

  override func setup() {
    // sends the files that the app was opened with, then the next ones
    command("received") { [unowned self] call in
      listener = call
      call.onClose { [weak self] in
        DispatchQueue.main.async { if self?.listener === call { self?.listener = nil } }
      }
      waiting.forEach(send)
      waiting = []
      return nil
    }
  }

  /// The delegate of the app is the one of Tauri: take the files before it, it keeps the links.
  override func onLaunch() {
    guard let delegate = UIApplication.shared.delegate else { return }
    let type: AnyClass = object_getClass(delegate)!
    let name = #selector(UIApplicationDelegate.application(_:open:options:))
    guard let method = class_getInstanceMethod(type, name) else { return }
    typealias Open =
      @convention(c) (AnyObject, Selector, UIApplication, NSURL, NSDictionary) -> Bool
    let tauri = unsafeBitCast(method_getImplementation(method), to: Open.self)
    let open: @convention(block) (AnyObject, UIApplication, NSURL, NSDictionary) -> Bool = {
      [weak self] delegate, app, url, options in
      guard let self, url.isFileURL else { return tauri(delegate, name, app, url, options) }
      return self.received(url as URL)
    }
    method_setImplementation(method, imp_implementationWithBlock(open))
  }

  private func received(_ url: URL) -> Bool {
    let files = FileManager.default
    let folder = files.temporaryDirectory.appendingPathComponent("received-\(UUID().uuidString)")
    let copy = folder.appendingPathComponent(url.lastPathComponent)
    let scoped = url.startAccessingSecurityScopedResource()
    defer { if scoped { url.stopAccessingSecurityScopedResource() } }
    do {
      try files.createDirectory(at: folder, withIntermediateDirectories: true)
      try files.copyItem(at: url, to: copy)
    } catch {
      NSLog("[pywui] a shared file cannot be read: \(error)")
      return false
    }
    // the copy that iOS made in the documents of the app
    if url.deletingLastPathComponent().lastPathComponent == "Inbox" { try? files.removeItem(at: url) }
    if listener == nil { waiting.append(copy) } else { send(copy) }
    return true
  }

  private func send(_ file: URL) { listener?.send(["files": [file.path]]) }
}
