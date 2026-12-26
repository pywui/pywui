package pytauri.background

/**
 * The name of this class in the apps built before Pywui 0.10. Android remembers it for the
 * periodic tasks: after an update of the app, they go on. `schedule` then moves them.
 */
class PythonJob : pywui.background.PythonJob()
