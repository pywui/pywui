package pywui.audio

import android.content.ComponentName
import android.net.Uri
import androidx.core.content.ContextCompat
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.PlaybackException
import androidx.media3.common.PlaybackParameters
import androidx.media3.common.Player
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken
import org.json.JSONObject
import pywui.Call
import pywui.Command
import pywui.Plugin

/** `pywui.audio`: a remote control of `AudioService`. */
class AudioPlugin : Plugin() {
  private var controller: MediaController? = null
  private val listeners = mutableSetOf<Call>()
  private var speed = 1f

  @Command
  fun play(call: Call) {
    val tracks = call.args.getJSONArray("tracks")
    val items = List(tracks.length()) { item(tracks.getJSONObject(it)) }
    val (index, position) = call.int("index") to call.double("position")
    withPlayer {
      it.setMediaItems(items, index, (position * 1000).toLong())
      it.setPlaybackSpeed(speed)
      it.prepare()
      it.play()
    }
  }

  @Command
  fun pause() = withPlayer { it.pause() }

  @Command
  fun resume() = withPlayer {
    if (it.playbackState == Player.STATE_IDLE) it.prepare() // after an error
    if (it.playbackState == Player.STATE_ENDED) it.seekToDefaultPosition()
    it.play()
  }

  @Command
  fun stop() = withPlayer {
    it.stop()
    it.clearMediaItems()
  }

  @Command
  fun next() = withPlayer { it.seekToNextMediaItem() }

  @Command
  fun previous() = withPlayer { it.seekToPrevious() }

  @Command
  fun seek(call: Call) {
    val position = (call.double("position") * 1000).toLong()
    withPlayer { it.seekTo(position) }
  }

  @Command
  fun speed(call: Call) {
    speed = call.double("speed").toFloat()
    withPlayer { it.playbackParameters = PlaybackParameters(speed) }
  }

  @Command
  fun state(): Map<String, Any?> = withPlayer(::describe)

  /** Sends the state now, then each change. */
  @Command
  fun changes(call: Call) = withPlayer {
    listeners += call
    call.onClose { onMain { listeners -= call } }
    call.send(describe(it))
  }

  private fun item(track: JSONObject): MediaItem {
    fun text(name: String) = track.getString(name).ifEmpty { null }
    val about = MediaMetadata.Builder()
      .setTitle(text("title"))
      .setArtist(text("artist"))
      .setAlbumTitle(text("album"))
      .setArtworkUri(if (track.isNull("artwork")) null else Uri.parse(track.getString("artwork")))
      .build()
    return MediaItem.Builder().setMediaId(track.getString("source")).setMediaMetadata(about).build()
  }

  private fun describe(player: Player): Map<String, Any?> {
    val none = player.mediaItemCount == 0
    return mapOf(
      "index" to if (none) -1 else player.currentMediaItemIndex,
      "playing" to player.isPlaying,
      "position" to player.currentPosition / 1000.0,
      "duration" to player.duration.takeIf { it != C.TIME_UNSET && !none }?.let { it / 1000.0 },
      "ended" to (!none && player.playbackState == Player.STATE_ENDED),
      "error" to player.playerError?.let { why(it) },
    )
  }

  private fun why(error: PlaybackException) =
    listOfNotNull(error.errorCodeName, error.cause?.message).joinToString(": ")

  /** Run `block` on the main thread, where the player lives, once the service is there. */
  private fun <T> withPlayer(block: (Player) -> T): T {
    val player = onMain { controller?.takeIf { it.isConnected } } ?: connect()
    return onMain { block(player) }
  }

  private fun connect(): MediaController {
    val player = waitFor<MediaController> { result ->
      onMain {
        val token = SessionToken(context, ComponentName(context, AudioService::class.java))
        val future = MediaController.Builder(context, token).buildAsync()
        val done = Runnable {
          try {
            result.complete(future.get())
          } catch (e: Exception) {
            result.completeExceptionally(e.cause ?: e)
          }
        }
        future.addListener(done, ContextCompat.getMainExecutor(context))
      }
    }
    onMain {
      controller = player
      player.addListener(
        object : Player.Listener {
          private val changes = intArrayOf(
            Player.EVENT_IS_PLAYING_CHANGED,
            Player.EVENT_MEDIA_ITEM_TRANSITION,
            Player.EVENT_PLAYBACK_STATE_CHANGED,
            Player.EVENT_PLAYER_ERROR,
            Player.EVENT_POSITION_DISCONTINUITY,
          )

          private var said: Any? = null

          override fun onEvents(player: Player, events: Player.Events) {
            if (!events.containsAny(*changes)) return
            val state = describe(player)
            if (state == said) return
            said = state
            listeners.toList().forEach { it.send(state) }
          }
        }
      )
    }
    return player
  }
}
