// Modified by kntp contributors.
package io.github.stoyickerorg.kntp.internal

import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withTimeoutOrNull
import okio.IOException
import kotlin.time.Duration

internal class NTPExchangeCoordinator(
  private val referenceClock: KotlinXDateTimeSystemClock,
  private val ntpPacketSerializer: NTPPacketSerializer,
  private val ntpPacketDeserializer: NTPPacketDeserializer,
) {
  suspend operator fun invoke(
    address: String,
    connectTimeout: Duration,
    queryReadTimeout: Duration,
    ntpVersion: UByte,
  ): NTPExchangeResult? {
    val ntpUdpSocketOperations = NTPUDPSocketOperations()
    return try {
      withTimeoutOrNull(connectTimeout) {
        ntpUdpSocketOperations.prepare(address, NTP_PORT_NUMBER)
      } ?: return null
      val ntpPacket = NTPPacket(versionNumber = ntpVersion.toInt(), mode = NTP_MODE_CLIENT)
      val requestTime = referenceClock.referenceEpochTime
      ntpPacket.transmitEpochTimestamp = EpochTimestamp(requestTime).asNTPTimestamp
      val buffer = ntpPacketSerializer(ntpPacket)
      withTimeoutOrNull(queryReadTimeout) {
        ntpUdpSocketOperations.exchange(buffer)
      } ?: return null
      val returnTime = referenceClock.referenceEpochTime
      ntpPacketDeserializer(buffer)?.takeIf {
        it.originateEpochTimestamp == ntpPacket.transmitEpochTimestamp &&
          it.transmitEpochTimestamp.bits != 0L
      }?.let { NTPExchangeResult(returnTime, it) }
    } catch (_: IOException) {
      currentCoroutineContext().ensureActive()
      null
    } finally {
      ntpUdpSocketOperations.tearDown()
    }
  }

  companion object {
    private const val NTP_MODE_CLIENT = 3
    private const val NTP_PORT_NUMBER = 123
  }
}
