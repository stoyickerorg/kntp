import io.github.stoyickerorg.kntp.NTPServer
import io.github.stoyickerorg.kntp.SynchronizedSNTPClient

fun main() {
  val client = SynchronizedSNTPClient(NTPServer("localhost"))
  client.disableSynchronization()
}
