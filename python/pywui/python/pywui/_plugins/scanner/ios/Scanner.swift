import AVFoundation
import UIKit

private let kinds: [String: AVMetadataObject.ObjectType] = [
  "qr": .qr, "aztec": .aztec, "datamatrix": .dataMatrix, "pdf417": .pdf417, "ean13": .ean13,
  "ean8": .ean8, "upce": .upce, "code39": .code39, "code93": .code93, "code128": .code128,
  "itf": .itf14,
]

/// `pywui.scanner`
final class ScannerPlugin: Plugin {
  override func setup() {
    // the code that the user scans; null if they gave up
    command("scan") { [unowned self] call in
      guard let camera = AVCaptureDevice.default(for: .video) else {
        throw PluginError("there is no camera")
      }
      if !(await AVCaptureDevice.requestAccess(for: .video)) { throw PluginError("denied") }
      var types = call.strings("kinds").compactMap { kinds[$0] }
      if types.contains(.itf14) { types.append(.interleaved2of5) }
      let scanner = try ScannerController(camera, types, try call.string("hint"))
      let parent = try viewController
      if parent is ScannerController { throw PluginError("the camera is open already") }
      let code: [String: String]? = await withCheckedContinuation { answer in
        scanner.answer = answer
        parent.present(scanner, animated: true)
      }
      return code
    }
  }
}

/// The camera over the whole screen, with a button to close.
private final class ScannerController: UIViewController, AVCaptureMetadataOutputObjectsDelegate {
  var answer: CheckedContinuation<[String: String]?, Never>?
  private let session = AVCaptureSession()
  private let picture: AVCaptureVideoPreviewLayer
  private let hint = UILabel()

  init(_ camera: AVCaptureDevice, _ types: [AVMetadataObject.ObjectType], _ text: String) throws {
    picture = AVCaptureVideoPreviewLayer(session: session)
    super.init(nibName: nil, bundle: nil)
    modalPresentationStyle = .fullScreen
    let output = AVCaptureMetadataOutput()
    session.addInput(try AVCaptureDeviceInput(device: camera))
    session.addOutput(output)
    output.setMetadataObjectsDelegate(self, queue: .main)
    output.metadataObjectTypes = types.filter(output.availableMetadataObjectTypes.contains)
    hint.text = text
  }

  required init?(coder: NSCoder) { nil }

  override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

  override func viewDidLoad() {
    view.backgroundColor = .black
    picture.videoGravity = .resizeAspectFill
    view.layer.addSublayer(picture)
    let close = UIButton(
      type: .close, primaryAction: UIAction { [unowned self] _ in finish(nil) })
    hint.textColor = .white
    hint.font = .preferredFont(forTextStyle: .body)
    hint.textAlignment = .center
    hint.numberOfLines = 0
    let safe = view.safeAreaLayoutGuide
    for item in [close, hint] {
      item.translatesAutoresizingMaskIntoConstraints = false
      view.addSubview(item)
    }
    NSLayoutConstraint.activate([
      close.topAnchor.constraint(equalTo: safe.topAnchor, constant: 12),
      close.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 12),
      close.widthAnchor.constraint(equalToConstant: 44),
      close.heightAnchor.constraint(equalToConstant: 44),
      hint.bottomAnchor.constraint(equalTo: safe.bottomAnchor, constant: -24),
      hint.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 24),
      hint.trailingAnchor.constraint(equalTo: safe.trailingAnchor, constant: -24),
    ])
  }

  override func viewDidLayoutSubviews() {
    picture.frame = view.bounds
    guard let side = view.window?.windowScene?.interfaceOrientation, let link = picture.connection,
      link.isVideoOrientationSupported
    else { return }
    link.videoOrientation = AVCaptureVideoOrientation(rawValue: side.rawValue) ?? .portrait
  }

  // starting the camera blocks for a moment
  override func viewWillAppear(_ animated: Bool) {
    super.viewWillAppear(animated)
    DispatchQueue.global().async { [session] in session.startRunning() }
  }

  override func viewDidDisappear(_ animated: Bool) {
    super.viewDidDisappear(animated)
    DispatchQueue.global().async { [session] in session.stopRunning() }
    finish(nil)  // closed by something else
  }

  func metadataOutput(
    _ output: AVCaptureMetadataOutput, didOutput objects: [AVMetadataObject], from: AVCaptureConnection
  ) {
    guard let code = objects.first as? AVMetadataMachineReadableCodeObject, let text = code.stringValue
    else { return }
    let type = code.type == .interleaved2of5 ? .itf14 : code.type
    guard let kind = kinds.first(where: { $0.value == type })?.key else { return }
    UINotificationFeedbackGenerator().notificationOccurred(.success)
    finish(["text": text, "kind": kind])
  }

  private func finish(_ code: [String: String]?) {
    guard let answer else { return }
    self.answer = nil
    if code != nil || !isBeingDismissed { dismiss(animated: true) }
    answer.resume(returning: code)
  }
}
