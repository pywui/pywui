import QuickLook
import UIKit

/// `pywui.files`: Python saves the files in the documents of the app, this shows them.
final class FilesPlugin: Plugin, QLPreviewControllerDataSource {
  private var file: NSURL?

  override func setup() {
    command("show") { [unowned self] call in
      file = NSURL(fileURLWithPath: try call.string("path"))
      let preview = QLPreviewController()
      preview.dataSource = self
      try viewController.present(preview, animated: true)
      return nil
    }
  }

  func numberOfPreviewItems(in controller: QLPreviewController) -> Int { file == nil ? 0 : 1 }

  func previewController(_ controller: QLPreviewController, previewItemAt index: Int) -> QLPreviewItem {
    file!
  }
}
