import PywuiHost

MainActor.assumeIsolated {
  // the plugins first: iOS wants some of them ready before the app is launched
  Bridge.attach(pywuiPlugins)
  showFailure(String(cString: pywui_start()))
}
