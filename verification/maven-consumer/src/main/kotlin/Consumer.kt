import io.github.stoyicker.kntp.NTPServer
import io.github.stoyicker.kntp.SynchronizedSNTPClient

fun compilePublishedApi() {
  val client = SynchronizedSNTPClient(NTPServer("localhost"))
  client.disableSynchronization()
}
