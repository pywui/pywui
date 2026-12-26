package pywui.host

import pywui.HostActivity

class MainActivity : HostActivity() {
  override val backgroundColor: String? = {{color}}
  override val edgeToEdge = {{edge_to_edge}}
}
