import PhotosUI
import QuickLook
import UIKit
import UniformTypeIdentifiers

/// `pywui.files`: Python saves the files in the documents of the app, this shows them, and
/// lets the user choose others.
final class FilesPlugin: Plugin, QLPreviewControllerDataSource, PHPickerViewControllerDelegate,
  UIDocumentPickerDelegate, UIAdaptivePresentationControllerDelegate
{
  private var file: NSURL?
  private var photos: CheckedContinuation<[PHPickerResult], Never>?
  private var documents: CheckedContinuation<[URL], Never>?

  override func setup() {
    command("show") { [unowned self] call in
      file = NSURL(fileURLWithPath: try call.string("path"))
      let preview = QLPreviewController()
      preview.dataSource = self
      try viewController.present(preview, animated: true)
      return nil
    }

    // copies in `folder` of what the user chooses; none if they gave up
    command("pick") { [unowned self] call in
      let folder = URL(fileURLWithPath: try call.string("folder"))
      let (kind, multiple) = (try call.string("kind"), try call.bool("multiple"))
      if photos != nil || documents != nil { throw PluginError("the user is choosing already") }
      return kind == "any"
        ? try await pickDocuments(multiple, folder)
        : try await pickPhotos(kind == "image" ? .image : .movie, multiple, folder)
    }
  }

  private func pickPhotos(_ type: UTType, _ multiple: Bool, _ folder: URL) async throws -> [String] {
    var options = PHPickerConfiguration()
    options.filter = type == .image ? .images : .videos
    options.selectionLimit = multiple ? 0 : 1
    options.preferredAssetRepresentationMode = .compatible  // JPEG and H.264, not HEIC and HEVC
    let picker = PHPickerViewController(configuration: options)
    picker.delegate = self
    let parent = try viewController
    let chosen = await withCheckedContinuation { answer in
      photos = answer
      parent.present(picker, animated: true)
      picker.presentationController?.delegate = self
    }
    var copies: [String] = []
    for (number, item) in chosen.enumerated() {
      copies.append(try await Self.copy(item.itemProvider, type, Self.place(folder, number)))
    }
    return copies
  }

  private func pickDocuments(_ multiple: Bool, _ folder: URL) async throws -> [String] {
    let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.item], asCopy: true)
    picker.allowsMultipleSelection = multiple
    picker.delegate = self
    let parent = try viewController
    let chosen = await withCheckedContinuation { answer in
      documents = answer
      parent.present(picker, animated: true)
      picker.presentationController?.delegate = self
    }
    return try chosen.enumerated().map { number, url in
      let copy = try Self.place(folder, number).appendingPathComponent(url.lastPathComponent)
      try FileManager.default.moveItem(at: url, to: copy)
      return copy.path
    }
  }

  /// Two files may have the same name: a folder for each.
  private static func place(_ folder: URL, _ number: Int) throws -> URL {
    let place = folder.appendingPathComponent(String(number))
    try FileManager.default.createDirectory(at: place, withIntermediateDirectories: true)
    return place
  }

  private static func copy(_ item: NSItemProvider, _ type: UTType, _ folder: URL) async throws -> String {
    try await withCheckedThrowingContinuation { answer in
      _ = item.loadFileRepresentation(forTypeIdentifier: type.identifier) { url, error in
        // the file is removed when this returns
        answer.resume(
          with: Result {
            guard let url else { throw error ?? PluginError("this file cannot be read") }
            let copy = folder.appendingPathComponent(url.lastPathComponent)
            try FileManager.default.copyItem(at: url, to: copy)
            return copy.path
          })
      }
    }
  }

  private func finish(photos chosen: [PHPickerResult] = [], documents urls: [URL] = []) {
    photos?.resume(returning: chosen)
    documents?.resume(returning: urls)
    (photos, documents) = (nil, nil)
  }

  func picker(_ picker: PHPickerViewController, didFinishPicking results: [PHPickerResult]) {
    picker.dismiss(animated: true)
    finish(photos: results)
  }

  func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
    finish(documents: urls)
  }

  func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) { finish() }

  /// Swiped down.
  func presentationControllerDidDismiss(_ controller: UIPresentationController) { finish() }

  func numberOfPreviewItems(in controller: QLPreviewController) -> Int { file == nil ? 0 : 1 }

  func previewController(_ controller: QLPreviewController, previewItemAt index: Int) -> QLPreviewItem {
    file!
  }
}
