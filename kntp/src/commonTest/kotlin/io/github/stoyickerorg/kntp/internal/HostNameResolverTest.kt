package io.github.stoyickerorg.kntp.internal

import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeout
import kotlin.test.Test
import kotlin.test.assertFalse
import kotlin.test.assertTrue
import kotlin.time.Duration
import kotlin.time.Duration.Companion.seconds

class HostNameResolverTest {
  @Test
  fun timeoutDoesNotWaitForSystemLookup() = runTest {
    val blocked = BlockedLookup()
    try {
      val result = async(Dispatchers.Default) { blocked.resolver("slow", 1.seconds, true, false) }
      blocked.started.await()
      assertTrue(result.await().none())
      assertFalse(blocked.finished.isCompleted)
      blocked.release.complete(Unit)
      blocked.finished.await()
      assertTrue(result.await().none())
    } finally {
      blocked.release.complete(Unit)
    }
  }

  @Test
  fun callerCancellationDoesNotWaitForSystemLookup() = runTest {
    val blocked = BlockedLookup()
    try {
      val result = async(Dispatchers.Default) {
        blocked.resolver("slow", Duration.INFINITE, true, false)
      }
      blocked.started.await()
      result.cancelAndJoin()
      assertTrue(result.isCancelled)
      assertFalse(blocked.finished.isCompleted)
    } finally {
      blocked.release.complete(Unit)
    }
  }

  @Test
  fun zeroTimeoutSkipsLookup() = runTest {
    val resolver = HostNameResolver { _, _, _ -> error("Unexpected lookup") }
    assertTrue(resolver("unused", Duration.ZERO, true, true).none())
  }

  @Test
  fun resolvesNumericAddressOnHostPlatform() = runTest {
    val addresses = withContext(Dispatchers.Default) {
      HostNameResolver()("127.0.0.1", 5.seconds, true, false)
    }
    assertTrue("127.0.0.1" in addresses)
  }

  private class BlockedLookup {
    val started = CompletableDeferred<Unit>()
    val release = CompletableDeferred<Unit>()
    val finished = CompletableDeferred<Unit>()
    val resolver = HostNameResolver { _, _, _ ->
      started.complete(Unit)
      // Deliberately block the worker like a synchronous OS call, with a real-time safety limit.
      runBlocking { withTimeout(10.seconds) { release.await() } }
      finished.complete(Unit)
      listOf("127.0.0.1")
    }
  }
}
