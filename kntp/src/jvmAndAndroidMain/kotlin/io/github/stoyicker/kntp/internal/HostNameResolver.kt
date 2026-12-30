// Modified by kntp contributors.
package io.github.stoyicker.kntp.internal

import io.github.stoyicker.kntp.ProtocolFamily
import java.net.Inet4Address
import java.net.Inet6Address
import java.net.InetAddress

internal actual fun resolveHost(
  hostName: String,
  includeINET: Boolean,
  includeINET6: Boolean,
): Iterable<String> = InetAddress.getAllByName(hostName).mapNotNull {
  val protocolFamily = when (it) {
    is Inet4Address -> ProtocolFamily.INET
    is Inet6Address -> ProtocolFamily.INET6
    else -> null
  }
  when {
    (protocolFamily == ProtocolFamily.INET && includeINET) ||
      (protocolFamily == ProtocolFamily.INET6 && includeINET6) -> it.hostAddress

    else -> null
  }
}
