import UIKit

/// `pywui.push`: the messages come through `NotificationPlugin`, the delegate of iOS.
final class PushPlugin: Plugin {
  private static var waiting: [CheckedContinuation<String, any Error>] = []
  private var received: Call?

  override func onLaunch() {
    // the delegate of the app is the one of Tauri, that does not know these two
    guard let delegate = UIApplication.shared.delegate else { return }
    let registered: @convention(block) (AnyObject, UIApplication, Data) -> Void = { _, _, token in
      MainActor.assumeIsolated {
        Self.answer(.success(token.map { String(format: "%02x", $0) }.joined()))
      }
    }
    let failed: @convention(block) (AnyObject, UIApplication, NSError) -> Void = { _, _, error in
      MainActor.assumeIsolated {
        Self.answer(.failure(PluginError("Apple gives no token: \(error.localizedDescription)")))
      }
    }
    let methods: [(Selector, Any)] = [
      (#selector(UIApplicationDelegate.application(_:didRegisterForRemoteNotificationsWithDeviceToken:)), registered),
      (#selector(UIApplicationDelegate.application(_:didFailToRegisterForRemoteNotificationsWithError:)), failed),
    ]
    for (selector, block) in methods {
      class_addMethod(type(of: delegate), selector, imp_implementationWithBlock(block), "v@:@@")
    }
    UIApplication.shared.delegate = delegate  // iOS looks again at what it answers
  }

  private static func answer(_ result: Result<String, any Error>) {
    let all = waiting
    waiting = []
    all.forEach { $0.resume(with: result) }
  }

  override func setup() {
    command("token") { _ in
      let token: String = try await withCheckedThrowingContinuation { answer in
        Self.waiting.append(answer)
        UIApplication.shared.registerForRemoteNotifications()
      }
      return token
    }

    command("received") { [unowned self] call in
      received = call
      call.onClose { [weak self] in self?.received = nil }
      return nil
    }

    NotificationCenter.default.addObserver(forName: remoteNotification, object: nil, queue: .main) {
      [weak self] note in
      let event = note.userInfo?["event"] as? [String: Any?]
      MainActor.assumeIsolated { self?.received?.send(event) }
    }
  }
}
