import AVFoundation
import MediaPlayer
import UIKit

private struct Track {
  let source: URL
  let title, artist, album: String
  let artwork: URL?
}

/// `pywui.audio`: the player, the lock screen and the buttons of the headsets.
final class AudioPlugin: Plugin {
  private let player = AVPlayer()
  private var tracks: [Track] = []
  private var index = -1
  private var speed: Float = 1
  private var ended = false
  private var error: String?
  private var artwork: MPMediaItemArtwork?
  private var listeners: [ObjectIdentifier: Call] = [:]
  private var said: NSDictionary?
  private var watched: NSKeyValueObservation?
  private var loading: NSKeyValueObservation?

  override func setup() {
    command("play") { [unowned self] call in
      let items = call.args["tracks"] as? [[String: Any]] ?? []
      tracks = try items.map { item in
        guard let source = URL(string: item["source"] as? String ?? "") else {
          throw PluginError("a track has no valid address")
        }
        func text(_ name: String) -> String { item[name] as? String ?? "" }
        return Track(
          source: source, title: text("title"), artist: text("artist"), album: text("album"),
          artwork: (item["artwork"] as? String).flatMap(URL.init))
      }
      let session = AVAudioSession.sharedInstance()
      try session.setCategory(.playback)
      try session.setActive(true)
      open(try call.int("index"), at: try call.double("position"))
      start()
      return nil
    }
    command("pause") { [unowned self] _ in
      player.pause()
      return nil
    }
    command("resume") { [unowned self] _ in
      if index >= 0 { try AVAudioSession.sharedInstance().setActive(true) }
      resume()
      return nil
    }
    command("stop") { [unowned self] _ in
      stop()
      return nil
    }
    command("next") { [unowned self] _ in
      _ = next()
      return nil
    }
    command("previous") { [unowned self] _ in
      previous()
      return nil
    }
    command("seek") { [unowned self] call in
      seek(try call.double("position"))
      return nil
    }
    command("speed") { [unowned self] call in
      speed = Float(try call.double("speed"))
      if player.timeControlStatus != .paused { player.rate = speed }
      return nil
    }
    command("state") { [unowned self] _ in state() }
    // sends the state now, then each change
    command("changes") { [unowned self] call in
      let id = ObjectIdentifier(call)
      listeners[id] = call
      call.onClose { [weak self] in DispatchQueue.main.async { self?.listeners[id] = nil } }
      call.send(state())
      return nil
    }
  }

  override func onLaunch() {
    watched = player.observe(\.timeControlStatus) { [weak self] _, _ in
      DispatchQueue.main.async { self?.changed() }
    }
    let center = NotificationCenter.default
    center.addObserver(
      self, selector: #selector(finished), name: .AVPlayerItemDidPlayToEndTime, object: nil)
    center.addObserver(
      self, selector: #selector(failed), name: .AVPlayerItemFailedToPlayToEndTime, object: nil)
    center.addObserver(
      self, selector: #selector(interrupted), name: AVAudioSession.interruptionNotification,
      object: nil)
    let remote = MPRemoteCommandCenter.shared()
    func on(_ button: MPRemoteCommand, _ run: @escaping (MPRemoteCommandEvent) -> Bool) {
      button.addTarget { run($0) ? .success : .noSuchContent }
    }
    on(remote.playCommand) { [unowned self] _ in resume() }
    on(remote.pauseCommand) { [unowned self] _ in
      player.pause()
      return true
    }
    on(remote.togglePlayPauseCommand) { [unowned self] _ in
      if player.timeControlStatus == .paused { return resume() }
      player.pause()
      return true
    }
    on(remote.nextTrackCommand) { [unowned self] _ in next() }
    on(remote.previousTrackCommand) { [unowned self] _ in
      previous()
      return true
    }
    on(remote.changePlaybackPositionCommand) { [unowned self] event in
      guard let event = event as? MPChangePlaybackPositionCommandEvent else { return false }
      seek(event.positionTime)
      return true
    }
  }

  private func open(_ number: Int, at position: Double = 0) {
    (index, ended, error, artwork) = (number, false, nil, nil)
    let item = AVPlayerItem(url: tracks[number].source)
    item.audioTimePitchAlgorithm = .timeDomain  // a voice keeps its tone
    loading = item.observe(\.status) { [weak self] _, _ in
      DispatchQueue.main.async { self?.loaded() }
    }
    player.replaceCurrentItem(with: item)
    if position > 0 { seek(position) }
    guard let address = tracks[number].artwork else { return }
    URLSession.shared.dataTask(with: address) { [weak self] data, _, _ in
      guard let image = data.flatMap(UIImage.init) else { return }
      DispatchQueue.main.async {
        guard let self, self.index == number, self.tracks.indices.contains(number),
          self.tracks[number].artwork == address
        else { return }
        self.artwork = MPMediaItemArtwork(boundsSize: image.size) { _ in image }
        self.changed()
      }
    }.resume()
  }

  private func start() { player.playImmediately(atRate: speed) }

  @discardableResult
  private func resume() -> Bool {
    if index < 0 { return false }
    if ended || error != nil { open(index) }
    start()
    return true
  }

  private func next() -> Bool {
    if index + 1 >= tracks.count { return false }
    open(index + 1)
    start()
    return true
  }

  /// Like all the players: the start of this track first.
  private func previous() {
    if index <= 0 || player.currentTime().seconds > 3 { return seek(0) }
    open(index - 1)
    start()
  }

  private func seek(_ position: Double) {
    ended = false
    let time = CMTime(seconds: position, preferredTimescale: 1000)
    player.seek(to: time, toleranceBefore: .zero, toleranceAfter: .zero) { [weak self] _ in
      DispatchQueue.main.async { self?.changed() }
    }
  }

  private func stop() {
    player.pause()
    player.replaceCurrentItem(with: nil)
    loading = nil
    (tracks, index, ended, error, artwork) = ([], -1, false, nil, nil)
    changed()
    try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
  }

  private func loaded() {
    if let failure = player.currentItem?.error {
      error = failure.localizedDescription
      player.pause()
    }
    changed()
  }

  /// The network was lost in the middle of a track.
  @objc private func failed(_ note: Notification) {
    let reason = note.userInfo?[AVPlayerItemFailedToPlayToEndTimeErrorKey] as? Error
    DispatchQueue.main.async { [self] in
      guard note.object as? AVPlayerItem === player.currentItem, player.currentItem != nil else {
        return
      }
      error = reason?.localizedDescription ?? "the track stopped"
      changed()
    }
  }

  @objc private func finished(_ note: Notification) {
    DispatchQueue.main.async { [self] in
      guard note.object as? AVPlayerItem === player.currentItem, player.currentItem != nil else {
        return
      }
      if !next() {
        ended = true
        changed()
      }
    }
  }

  /// A phone call: AVPlayer stopped by itself.
  @objc private func interrupted(_ note: Notification) {
    let info = note.userInfo ?? [:]
    let type = info[AVAudioSessionInterruptionTypeKey] as? UInt
    let options = info[AVAudioSessionInterruptionOptionKey] as? UInt ?? 0
    let goOn = AVAudioSession.InterruptionOptions(rawValue: options).contains(.shouldResume)
    if type == AVAudioSession.InterruptionType.ended.rawValue, goOn {
      DispatchQueue.main.async { self.resume() }
    }
  }

  private func state() -> [String: Any?] {
    let item = player.currentItem
    let duration = item?.duration.seconds
    let position = player.currentTime().seconds
    return [
      "index": index,
      "playing": player.timeControlStatus == .playing,
      "position": item == nil || !position.isFinite ? 0 : position,
      "duration": duration.flatMap { $0.isFinite ? $0 : nil },
      "ended": ended,
      "error": error,
    ]
  }

  /// Tell Python and the lock screen.
  private func changed() {
    let state = state()
    let now = state.mapValues { $0 ?? NSNull() } as NSDictionary
    if now != said { listeners.values.forEach { $0.send(state) } }
    said = now
    let remote = MPRemoteCommandCenter.shared()
    remote.nextTrackCommand.isEnabled = index + 1 < tracks.count
    guard tracks.indices.contains(index) else {
      MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
      return
    }
    let track = tracks[index]
    var info: [String: Any] = [
      MPMediaItemPropertyTitle: track.title,
      MPMediaItemPropertyArtist: track.artist,
      MPMediaItemPropertyAlbumTitle: track.album,
      MPNowPlayingInfoPropertyElapsedPlaybackTime: state["position"] as? Double ?? 0,
      MPNowPlayingInfoPropertyPlaybackRate: player.timeControlStatus == .playing ? speed : 0,
    ]
    if let duration = state["duration"] as? Double { info[MPMediaItemPropertyPlaybackDuration] = duration }
    if let artwork { info[MPMediaItemPropertyArtwork] = artwork }
    MPNowPlayingInfoCenter.default().nowPlayingInfo = info
  }
}
