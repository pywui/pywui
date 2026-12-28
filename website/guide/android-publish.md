# Share and Publish

## Give the app to a friend

```sh
uv run pywui android keystore
uv run pywui android build --apk
```

The first command makes [your key](#your-key), once. The second one ends with the path of the file:

```text
[pywui] built .../src-android/app/build/outputs/apk/release/app-release.apk (21 MB)
```

Send this **APK** by a link, by mail, with WhatsApp... On the phone, open it and accept to install an app from this source.

The file is for the phones with a 64-bit ARM processor: nearly all since 2017.

::: warning Google asks who you are
Google is starting to require that the makers of apps are [verified](https://developer.android.com/developer-verification),
also outside Google Play. It began in a few countries in September 2026, and extends to the others in 2027. Look at this page
before you share your app widely.
:::

## Your key

A key **signs** your app: it proves that an update comes from you. `android keystore` puts it in your home folder:

```text
~/.pywui/water.keystore     the key
~/.pywui/water.env          its password
```

(on Windows, `C:\Users\you\.pywui`). `android build` uses it by itself.

::: danger Copy these two files somewhere safe, today
An external disk, a password manager... **Without them, you can no longer update your app.** Never put them in git, never
send them to anyone.
:::

## Publish on Google Play

### 1. Your account

Create it on the [Google Play Console](https://play.google.com/console). Google asks for a payment, once, and checks your
identity: allow some days.

### 2. Everything at once

```sh
uv run pywui android publish
```

This command prepares what Google Play asks for, in the folder `store/`, and says what is missing. Run it again until it is happy:

| In `store/` | You |
|---|---|
| `icon.png`, 512 × 512, and `feature.png`, a banner of 1024 × 500 | made from your icon: replace them if you want better |
| `en-US/title.txt`, `short.txt`, `full.txt` | write them: 30, 80 and 4000 characters at most. Another language: a folder next to it, like `fr-FR` |
| `screenshots/` | from 2 to 8: open the app on a phone, then `pywui android publish --screenshot` |

It also checks the security of the app ([`audit`](../reference/cli.md#audit)), its identifier, its icon, and the version of Android it is made for. Then it makes
[your key](#your-key) if you have none, and the file for Google Play. `--check` stops before these two.

Nothing is sent to Google: you drop the files in the console, below. Keep `store/` in git.

### 3. Only the file

```sh
uv run pywui android build
```

It makes an **AAB**, the format of Google Play:

```text
[pywui] built .../src-android/app/build/outputs/bundle/release/app-release.aab (22 MB)
```

Each phone downloads less than that: Google sends it only its part.

### 4. The app in the console

1. **Create app**: name, language, app or game, free or paid.
2. Follow the list **Set up your app**: privacy policy (a web page), who it is for, what data you collect. Be exact about the
   [permissions](phone.md) that you turned on.
3. **Store listing**: the texts and the pictures of `store/`.

### 5. Test, then publish

1. In **Testing → Internal testing**, create a release, drop the `.aab` file, and add the e-mail addresses of some friends.
   They install the app from Google Play in some minutes. Start with this.
2. A **personal** account made after November 2023 must then do a closed test: at least
   [12 testers during 14 days in a row](https://support.google.com/googleplay/android-developer/answer/14151465). Ask 15 or 20
   people, some will leave.
3. Then **Production → Create new release**. Google looks at the app before it is public.

::: tip Accept "Play App Signing"
Google then keeps the final key, and yours only proves that you send the file. If you lose it, Google can replace it.
:::

### 6. An update

1. Increase `version` in `app.toml`: `1.0.0` → `1.0.1`.
2. `uv run pywui android publish`
3. A new release in the console, with the new file.

## Before you publish

- [ ] The [identifier](android-customize.md#the-identifier) is the good one: it can never change.
- [ ] You tried `android run --release` on a real phone, without the computer.
- [ ] You tried without internet, after a refusal of each permission, and with a big text (Settings → Display).
- [ ] Nothing secret is in the code: anyone can open an APK. A password or an API key belongs on a server.
- [ ] The key and its password are saved in two places.

## With GitHub or GitLab

```sh
uv run pywui ci --github      # once (or --gitlab)
uv run pywui ci secrets       # once: sends your key to the repository
uv run pywui release patch    # for each version
```

The release then has the `.apk`, to share, and the `.aab`, for Google Play, with the apps of the computers. See
[Release from GitHub or GitLab](ci.md).
