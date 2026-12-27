// Modified by kntp contributors.
@file:Suppress("DuplicatedCode") // We need the duplicated variable list for performance reasons

package io.github.stoyickerorg.kntp.internal

import kotlin.time.Duration
import kotlin.time.Duration.Companion.milliseconds

internal data class NTPExchangeResult(
  val returnTime: Duration,
  val ntpPacket: NTPPacket,
) {
  val roundTripDelay: Duration
    get() = ntpPacket.run {
      val originEpochMillis = originateTimestamp.asEpochTimestamp.epochTime.inWholeMilliseconds
      val receiveBits = receiveTimestamp.bits
      val receiveEpochMillis = receiveTimestamp.asEpochTimestamp.epochTime.inWholeMilliseconds
      val transmitBits = transmitTimestamp.bits
      val transmitEpochMillis = transmitTimestamp.asEpochTimestamp
        .epochTime
        .inWholeMilliseconds
      val returnTimeMillis = returnTime.inWholeMilliseconds
      if (receiveBits == 0L || transmitBits == 0L) {
        return@run if (returnTimeMillis >= originEpochMillis) {
          (returnTimeMillis - originEpochMillis).milliseconds
        } else {
          Duration.INFINITE
        }
      }
      var delayMillis = returnTimeMillis - originEpochMillis
      val deltaMillis = transmitEpochMillis - receiveEpochMillis
      if (deltaMillis <= delayMillis) {
        delayMillis -= deltaMillis
      } else if (deltaMillis - delayMillis == 1L) {
        if (delayMillis != 0L) {
          delayMillis = 0
        }
      }
      delayMillis.milliseconds
    }

  val clockOffset: Duration
    get() = ntpPacket.run {
      val originBits = originateTimestamp.bits
      val originEpochMillis = originateTimestamp.asEpochTimestamp.epochTime.inWholeMilliseconds
      val receiveBits = receiveTimestamp.bits
      val receiveEpochMillis = receiveTimestamp.asEpochTimestamp.epochTime.inWholeMilliseconds
      val transmitBits = transmitTimestamp.bits
      val transmitEpochMillis = transmitTimestamp.asEpochTimestamp
        .epochTime
        .inWholeMilliseconds
      val returnTimeMillis = returnTime.inWholeMilliseconds
      if (originBits == 0L) {
        if (transmitBits != 0L) {
          return@run (transmitEpochMillis - returnTimeMillis).milliseconds
        }
        return@run Duration.INFINITE
      }
      if (receiveBits == 0L || transmitBits == 0L) {
        if (receiveBits != 0L) {
          return@run (receiveEpochMillis - originEpochMillis).milliseconds
        }
        if (transmitBits != 0L) {
          return@run (transmitEpochMillis - returnTimeMillis).milliseconds
        }
        return@run Duration.INFINITE
      }
      ((receiveEpochMillis - originEpochMillis + transmitEpochMillis - returnTimeMillis) / 2)
        .milliseconds
    }
}
