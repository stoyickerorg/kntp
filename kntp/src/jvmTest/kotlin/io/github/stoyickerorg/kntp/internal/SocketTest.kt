package io.github.stoyickerorg.kntp.internal

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import kotlinx.coroutines.withTimeoutOrNull
import java.io.IOException
import java.net.DatagramPacket
import java.net.DatagramSocket
import kotlin.test.Test
import kotlin.test.assertFailsWith
import kotlin.test.assertNull

class SocketTest {
  @Test
  fun truncatedReplyIsAnIoFailure() = runBlocking {
    DatagramSocket(0).use { server ->
      server.soTimeout = 5000
      val reply = launch(Dispatchers.IO) {
        val packet = DatagramPacket(ByteArray(48), 48)
        server.receive(packet)
        packet.length = 1
        server.send(packet)
      }
      val socket = NTPUDPSocketOperations()
      try {
        socket.prepare("127.0.0.1", server.localPort)
        assertFailsWith<IOException> {
          withTimeout(5000) { socket.exchange(ByteArray(48)) }
        }
        reply.join()
      } finally {
        socket.tearDown()
      }
    }
  }

  @Test
  fun timeoutClosesBlockedReceive() = runBlocking {
    DatagramSocket(0).use { silentServer ->
      val socket = NTPUDPSocketOperations()
      socket.prepare("127.0.0.1", silentServer.localPort)
      try {
        assertNull(withTimeoutOrNull(100) { socket.exchange(ByteArray(48)) })
      } finally {
        socket.tearDown()
      }
    }
  }
}
