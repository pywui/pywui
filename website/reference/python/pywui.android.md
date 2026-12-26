---
outline: [2, 3]
---

# pywui.android

Android features written in Kotlin, called from Python: see [`pywui.mobile`](/reference/python/pywui.mobile).

An `AndroidPlugin` is a [MobilePlugin](/reference/python/pywui.mobile#pywui-mobile-mobileplugin), which also works on
iOS, with the permissions of Android.

## IS_ANDROID <Badge type="info" text="attribute" /> {#pywui-android-is_android-const}

```python
IS_ANDROID = hasattr(sys, 'getandroidapilevel')
```

Whether the app runs on Android.

## AndroidPlugin <Badge type="info" text="class" /> {#pywui-android-androidplugin}

```python
class AndroidPlugin
```

**Bases:** `MobilePlugin`

The Kotlin plugin `name`, as declared in its `plugin.toml`.

### request_permission <Badge type="info" text="method" /> <Badge type="info" text="async" /> {#pywui-android-androidplugin-request_permission}

```python
async def request_permission(*names: str = ()) -> bool
```

Ask the user for permissions (`android.permission.CAMERA`), if needed.

`plugin.toml` lists them too. Android shows its dialog the first times only;
returns whether they are granted.

## AndroidPluginError <Badge type="info" text="attribute" /> {#pywui-android-androidpluginerror}

```python
AndroidPluginError = MobilePluginError
```
