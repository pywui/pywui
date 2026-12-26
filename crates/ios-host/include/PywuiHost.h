// The native side of a pywui app on iOS: `crates/ios-host/src`.
#pragma once
#include <stdint.h>

/// Answers the JSON `{"ok": ...}` or `{"error": ...}`, allocated by `malloc`.
typedef char *_Nonnull (*PywuiCall)(const char *_Nonnull plugin, const char *_Nonnull command,
                                      const char *_Nonnull args, int64_t id);
typedef void (*PywuiClose)(int64_t id);

/// What Python calls; before `pywui_start`.
void pywui_set_bridge(PywuiCall _Nonnull call, PywuiClose _Nonnull close);
/// An event of the call `id`, for Python; from any thread.
void pywui_event(int64_t id, const char *_Nonnull json);
/// Run Python and the app, on the main thread. Only returns if it cannot start: why.
const char *_Nonnull pywui_start(void);
