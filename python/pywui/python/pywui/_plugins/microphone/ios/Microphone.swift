import AVFoundation

/// `pywui.microphone`
final class MicrophonePlugin: Plugin {
  private var recorder: AVAudioRecorder?

  override func setup() {
    command("start") { [unowned self] call in
      let file = URL(fileURLWithPath: try call.string("path"))
      let session = AVAudioSession.sharedInstance()
      let allowed = await withCheckedContinuation { answer in
        session.requestRecordPermission { answer.resume(returning: $0) }
      }
      if !allowed { throw PluginError("denied") }
      if recorder != nil { throw PluginError("running") }
      try session.setCategory(.playAndRecord, options: [.defaultToSpeaker, .allowBluetooth])
      try session.setActive(true)
      let new = try AVAudioRecorder(
        url: file,
        settings: [
          AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: 44_100, AVNumberOfChannelsKey: 1,
          AVEncoderBitRateKey: 96_000,
        ])
      new.isMeteringEnabled = true
      if !new.record() { throw PluginError("the microphone did not start") }
      recorder = new
      return nil
    }

    command("stop") { [unowned self] _ in
      guard let recorder else { return 0.0 }
      self.recorder = nil
      let length = recorder.currentTime
      recorder.stop()
      // the music of another app goes on
      try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
      return length
    }

    // 60 dB under the maximum is a silence
    command("level") { [unowned self] _ in
      guard let recorder else { return 0.0 }
      recorder.updateMeters()
      return min(max(1 + Double(recorder.peakPower(forChannel: 0)) / 60, 0), 1)
    }
  }
}
