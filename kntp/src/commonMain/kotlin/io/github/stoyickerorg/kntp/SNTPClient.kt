// Modified by kntp contributors.
package io.github.stoyickerorg.kntp

import io.github.stoyickerorg.kntp.internal.SNTPClientImpl
import kotlinx.coroutines.Job
import okio.Path.Companion.toPath
import kotlin.experimental.ExperimentalObjCRefinement
import kotlin.native.HiddenFromObjC
import kotlin.time.Duration
import kotlin.time.Duration.Companion.seconds

/**
 * Constructs a new SNTP client that can be requested to periodically interact with the provided
 * [ntpServers] to obtain information about their provided time.
 *
 * @param ntpServers Representation of supported unicast NTP sources.
 * @param synchronizationInterval The amount of time to wait between a sync finishing and the next
 * one being started.
 * @param backupFilePath A path to a file that will be used to save the selected received NTP
 * packets, as well as to read packets before one is available from the network. If `null` then
 * [currentEpochTime] is guaranteed to return `null` from program start-up until at least one valid NTP
 * packet has been received and processed. If not `null` but writing or reading fail when attempted,
 * program execution will continue as if it had been `null` until the next attempt.
 */
@OptIn(ExperimentalObjCRefinement::class)
@HiddenFromObjC
class SNTPClient(
  vararg val ntpServers: NTPServer,
  val synchronizationInterval: Duration = 64.seconds,
  val backupFilePath: String? = null,
) {
  init {
    require(synchronizationInterval.isPositive()) { "Synchronization interval must be positive" }
  }

  private val delegate = SNTPClientImpl(
    ntpServers,
    backupFilePath?.toPath(),
    synchronizationInterval,
  )

  /**
   * Estimated time since the Unix epoch as a [Duration], or null until an estimate is available.
   */
  val currentEpochTime by delegate::currentEpochTime

  /**
   * Returns the estimated [Duration] since the Unix epoch. Suspends until a backup or network
   * result is available. Use a coroutine timeout to bound the wait while offline.
   */
  suspend fun epochTime() = delegate.epochTime()

  /**
   * Starts periodic synchronization. If it's already started, it does nothing. Otherwise, it
   * requests an immediate dispatch of a synchronization and subsequent ones
   * [synchronizationInterval] after each other.
   *
   * @return The [Job] for the task that will run the requested synchronization activity update.
   */
  fun enableSynchronization() = delegate.enableSynchronization()

  /**
   * Stops periodic synchronization if already started, does nothing otherwise. Safe to call
   * repeatedly.
   *
   * @return The [Job] for the task that will run the requested synchronization activity update.
   */
  fun disableSynchronization() = delegate.disableSynchronization()
}

/** Starts polling immediately. The first estimate may still be pending on return. */
@OptIn(ExperimentalObjCRefinement::class)
@HiddenFromObjC
@Suppress("ktlint:standard:function-naming")
fun SynchronizedSNTPClient(
  vararg ntpServers: NTPServer,
  synchronizationInterval: Duration = 64.seconds,
  backupFilePath: String? = null,
) = SNTPClient(
  *ntpServers,
  synchronizationInterval = synchronizationInterval,
  backupFilePath = backupFilePath,
).apply { enableSynchronization() }
