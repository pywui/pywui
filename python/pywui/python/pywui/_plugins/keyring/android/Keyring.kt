package pywui.keyring

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties.BLOCK_MODE_GCM
import android.security.keystore.KeyProperties.ENCRYPTION_PADDING_NONE
import android.security.keystore.KeyProperties.KEY_ALGORITHM_AES
import android.security.keystore.KeyProperties.PURPOSE_DECRYPT
import android.security.keystore.KeyProperties.PURPOSE_ENCRYPT
import android.util.Base64
import java.security.GeneralSecurityException
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import pywui.Call
import pywui.Command
import pywui.Plugin

private const val ALIAS = "pywui-keyring"

/** `pywui.keyring`: AES-GCM, with a key that stays in the Keystore of the phone. */
class KeyringPlugin : Plugin() {
  private val file get() = context.getSharedPreferences(ALIAS, Context.MODE_PRIVATE)

  @Command
  fun get(call: Call): String? {
    val name = call.string("key")
    val saved = file.getString(name, null) ?: return null
    return try {
      val data = Base64.decode(saved, Base64.NO_WRAP)
      val cipher = cipher()
      cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, data, 0, 12))
      cipher.updateAAD(name.toByteArray()) // a secret cannot take the place of another
      String(cipher.doFinal(data, 12, data.size - 12))
    } catch (e: GeneralSecurityException) {
      null // a backup, on a new phone: the key did not follow
    }
  }

  @Command
  fun set(call: Call) {
    val name = call.string("key")
    val cipher = cipher()
    cipher.init(Cipher.ENCRYPT_MODE, key())
    cipher.updateAAD(name.toByteArray())
    val data = cipher.iv + cipher.doFinal(call.string("value").toByteArray())
    check(file.edit().putString(name, Base64.encodeToString(data, Base64.NO_WRAP)).commit())
  }

  @Command
  fun delete(call: Call): Boolean {
    val name = call.string("key")
    return file.contains(name) && file.edit().remove(name).commit()
  }

  private fun cipher() = Cipher.getInstance("AES/GCM/NoPadding")

  @Synchronized
  private fun key(): SecretKey {
    val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    (store.getKey(ALIAS, null) as SecretKey?)?.let { return it }
    val spec = KeyGenParameterSpec.Builder(ALIAS, PURPOSE_ENCRYPT or PURPOSE_DECRYPT)
      .setBlockModes(BLOCK_MODE_GCM)
      .setEncryptionPaddings(ENCRYPTION_PADDING_NONE)
      .setKeySize(256)
      .build()
    return KeyGenerator.getInstance(KEY_ALGORITHM_AES, "AndroidKeyStore").run {
      init(spec)
      generateKey()
    }
  }
}
