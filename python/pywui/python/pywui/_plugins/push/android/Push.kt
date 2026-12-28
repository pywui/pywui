package pywui.push

import com.google.firebase.messaging.FirebaseMessaging
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import org.json.JSONObject
import pywui.Call
import pywui.Command
import pywui.Plugin
import pywui.PluginException
import pywui.notification.showRemote

/** Those of the server, while the app is open. Closed, Android shows them itself. */
private var received: Call? = null

class PushService : FirebaseMessagingService() {
  override fun onMessageReceived(message: RemoteMessage) {
    val data = JSONObject(message.data as Map<*, *>)
    val shown = message.notification
    // Android shows nothing for the app that the user looks at; an iPhone does
    if (shown != null) showRemote(this, shown.title ?: "", shown.body ?: "", data)
    received?.send(
      mapOf("title" to shown?.title, "body" to shown?.body, "data" to data),
    )
  }
}

/** `pywui.push`. The project of Firebase is in `res/values/pywui_push.xml`. */
class PushPlugin : Plugin() {
  @Command
  fun token(): String = waitFor { result ->
    FirebaseMessaging.getInstance().token.addOnCompleteListener { task ->
      if (task.isSuccessful) {
        result.complete(task.result)
      } else {
        result.completeExceptionally(PluginException("Firebase gives no token: ${task.exception?.message}"))
      }
    }
  }

  @Command
  fun received(call: Call) {
    received = call
    call.onClose { if (received === call) received = null }
  }
}
