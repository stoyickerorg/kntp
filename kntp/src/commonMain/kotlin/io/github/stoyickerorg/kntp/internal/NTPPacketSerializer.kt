// Modified by kntp contributors.
package io.github.stoyickerorg.kntp.internal

internal class NTPPacketSerializer {
  operator fun invoke(ntpPacket: NTPPacket) = ntpPacket.run {
    ByteArray(48).apply {
      set(0, ((0 shl 6) or (versionNumber shl 3) or mode).toByte())
      transmitTimestamp.toByteArray().copyInto(this, destinationOffset = 40)
    }
  }

  private fun NTPTimestamp.toByteArray(): ByteArray =
    ByteArray(Long.SIZE_BYTES) { index ->
      (bits ushr ((Long.SIZE_BYTES - 1 - index) * Byte.SIZE_BITS)).toByte()
    }
}
