import io.github.stoyickerorg.kntp.NTPServer
import io.github.stoyickerorg.kntp.SynchronizedSNTPClient

fun compilePublishedApi() {
  val client = SynchronizedSNTPClient(NTPServer("localhost"))
  client.disableSynchronization()
}
