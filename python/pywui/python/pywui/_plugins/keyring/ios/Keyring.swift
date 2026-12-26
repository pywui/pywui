import Foundation
import Security

/// `pywui.keyring`: the Keychain. The secrets do not leave this iPhone.
final class KeyringPlugin: Plugin {
  override func setup() {
    command("get") { call in
      var query = try Self.item(call)
      query[kSecReturnData] = true
      var found: CFTypeRef?
      let status = SecItemCopyMatching(query as CFDictionary, &found)
      if status == errSecItemNotFound { return nil }
      try Self.check(status)
      return (found as? Data).flatMap { String(data: $0, encoding: .utf8) }
    }

    command("set") { call in
      let item = try Self.item(call)
      let value: [CFString: Any] = [
        kSecValueData: Data(try call.string("value").utf8),
        // the tasks in the background need them while the screen is locked
        kSecAttrAccessible: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
      ]
      let status = SecItemUpdate(item as CFDictionary, value as CFDictionary)
      if status != errSecItemNotFound {
        try Self.check(status)
      } else {
        try Self.check(SecItemAdd(item.merging(value) { $1 } as CFDictionary, nil))
      }
      return nil
    }

    command("delete") { call in
      let status = SecItemDelete(try Self.item(call) as CFDictionary)
      if status == errSecItemNotFound { return false }
      try Self.check(status)
      return true
    }
  }

  private static func item(_ call: Call) throws -> [CFString: Any] {
    [
      kSecClass: kSecClassGenericPassword,
      kSecAttrService: Bundle.main.bundleIdentifier ?? "pywui",
      kSecAttrAccount: try call.string("key"),
    ]
  }

  private static func check(_ status: OSStatus) throws {
    if status == errSecSuccess { return }
    let text = SecCopyErrorMessageString(status, nil) as String? ?? "error"
    throw PluginError("the Keychain: \(text) (\(status))")
  }
}
