package pywui.audio

import android.app.PendingIntent
import android.content.Intent
import androidx.annotation.OptIn
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.util.UnstableApi
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.session.MediaSession
import androidx.media3.session.MediaSessionService
import com.google.common.util.concurrent.Futures
import com.google.common.util.concurrent.ListenableFuture

/** Keeps the app alive while it plays, with the notification that the lock screen shows. */
class AudioService : MediaSessionService() {
  private var session: MediaSession? = null

  @OptIn(UnstableApi::class)
  override fun onCreate() {
    super.onCreate()
    val music = AudioAttributes.Builder()
      .setUsage(C.USAGE_MEDIA)
      .setContentType(C.AUDIO_CONTENT_TYPE_MUSIC)
      .build()
    val player = ExoPlayer.Builder(this)
      .setAudioAttributes(music, true) // it stops for a call
      .setHandleAudioBecomingNoisy(true) // and when the headset is unplugged
      .setWakeMode(C.WAKE_MODE_NETWORK)
      .build()
    val builder = MediaSession.Builder(this, player).setCallback(Tracks())
    packageManager.getLaunchIntentForPackage(packageName)?.let {
      builder.setSessionActivity(PendingIntent.getActivity(this, 0, it, PendingIntent.FLAG_IMMUTABLE))
    }
    session = builder.build()
  }

  override fun onGetSession(controller: MediaSession.ControllerInfo) = session

  /** The app was swiped away: the music goes on, but a pause is the end. */
  override fun onTaskRemoved(rootIntent: Intent?) {
    if (session?.player?.isPlaying != true) stopSelf()
  }

  override fun onDestroy() {
    session?.run {
      player.release()
      release()
    }
    session = null
    super.onDestroy()
  }
}

/** The address of a track is not sent between a controller and its session: its id is. */
private class Tracks : MediaSession.Callback {
  override fun onAddMediaItems(
    session: MediaSession,
    controller: MediaSession.ControllerInfo,
    items: List<MediaItem>,
  ): ListenableFuture<List<MediaItem>> =
    Futures.immediateFuture(items.map { it.buildUpon().setUri(it.mediaId).build() })
}
