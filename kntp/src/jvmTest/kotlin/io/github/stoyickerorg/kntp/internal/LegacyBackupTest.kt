package io.github.stoyickerorg.kntp.internal

import okio.Path.Companion.toPath
import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.time.Duration.Companion.seconds

class LegacyBackupTest {
  @Test
  fun readsLegacyIsoDurationBackup() {
    val file = File.createTempFile("legacy", ".json")
    try {
      file.writeText(
        """{"synchronizedEpochTime":"PT2M3S","synchronizedAtReferenceEpochTime":"PT2M"}""",
      )
      val restored = SynchronizationResultProcessor(file.path.toPath()).synchronizationResult
      assertEquals(SynchronizationResult(123.seconds, 120.seconds), restored)
    } finally {
      file.delete()
    }
  }
}
