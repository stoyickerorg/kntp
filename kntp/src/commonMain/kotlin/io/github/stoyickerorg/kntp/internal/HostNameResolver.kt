// Modified by kntp contributors.
package io.github.stoyickerorg.kntp.internal

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.IO
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.time.Duration

internal expect fun resolveHost(
  hostName: String,
  includeINET: Boolean,
  includeINET6: Boolean,
): Iterable<String>

internal class HostNameResolver(
  private val lookup: (String, Boolean, Boolean) -> Iterable<String> = ::resolveHost,
) {
  suspend operator fun invoke(
    hostName: String,
    timeout: Duration,
    includeINET: Boolean,
    includeINET6: Boolean,
  ): Iterable<String> = withTimeoutOrNull(timeout) {
    // A structured child would keep the caller waiting for the blocking call to finish.
    val request = dnsWorkers.async { lookup(hostName, includeINET, includeINET6) }
    try {
      request.await()
    } finally {
      // Skip work still queued and discard late results from running lookups.
      request.cancel()
    }
  } ?: emptySet()

  private companion object {
    // Limit calls that can remain blocked in the system resolver across all clients.
    val dnsWorkers = CoroutineScope(SupervisorJob() + Dispatchers.IO.limitedParallelism(4))
  }
}
