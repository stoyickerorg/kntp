### Contributing code

See [the merge policy](.github/MERGING.md) for queue settings, required
reviews and how to check live rules without modifying them.

1. Fork the repository.
2. Create your branch.
3. Commit your changes.
4. Push the branch to your fork.
5. Create a new pull request on this repository from your branch.

## Upstream notices

Files written for kntp need no fork notice. When modifying a file inherited
from NetworkTime, keep its existing change notice or add one if missing
under [Apache 2.0 section 4(b)](LICENSE). One notice covers subsequent edits.

## Run checks

Use a full JDK with javac and jlink (CI uses Temurin 25) and Android SDK 37.
Install a Java 8 JDK alongside it for the minimum-runtime test. If Gradle
cannot discover it, set JAVA_HOME_8_X64 and pass
`-Dorg.gradle.java.installations.fromEnv=JAVA_HOME_8_X64`.

```sh
./gradlew :kntp:jvmTest :kntp:testOnJava8 :kntp:testAndroidHostTest :kntp:verifyPublications
.scripts/check_ktlint.sh
python3 -B -m unittest discover -s .scripts/github
```

Local Gradle builds reuse configuration and task outputs and run independent
projects in parallel. Adjust `--max-workers` for available memory. To diagnose
stale state, use `--no-build-cache --no-configuration-cache --rerun-tasks`.

### Dependency verification

The root build verifies downloaded artifacts and metadata using SHA-256
and OpenPGP. Gradle uses the public keys in `gradle/verification-keyring.keys`
with key servers disabled. Keep checksums for unsigned artifacts and for
signed files whose signatures may be unavailable.

For an intentional update, refresh the regular and CodeQL dependency sets.
In PowerShell, quote the comma-separated argument.

```sh
./gradlew --write-verification-metadata 'pgp,sha256' help
./gradlew -Pcodeql --write-verification-metadata 'pgp,sha256' help
git diff -- gradle/verification-metadata.xml gradle/verification-keyring.keys
```

For dependencies resolved only during a task, run that task with the same
write flag on the affected platform. Review generated trust rules and check
new hashes against independent publisher information where available.
Confirm a new signer's full fingerprint independently before adding its
armored public key. Scope trust to the relevant group or module. Investigate
signature failures, ignored keys and changed checksums before committing.
Rerun the affected checks without the write flag.

### Optional shared cache

With Python 3 and an authenticated GitHub CLI, run
`.scripts/gradle-with-cache :kntp:jvmTest` from a trusted checkout. This
opts into trusting compiled outputs from stoyickerorg/kntp main. The helper
checks for a recent successful push, validates the artifact digest, and
imports missing task keys under `.gradle/main-cache`. It never uploads.
Delete that directory to reset. Ordinary Gradle invocations stay independent.

The producer exports at most 64 MiB from a dedicated Linux task cache and
keeps it for two days. The wrapper skips repeat downloads and continues
locally if offline. This is a snapshot, so a warm machine or a different
toolchain may see no benefit.

### CI cache policy

[Enhanced caching](https://github.com/gradle/actions/blob/v6.5.0/docs/setup-gradle.md#enhanced-caching)
restores Gradle User Home, including dependencies and the wrapper, using
compatible earlier entries when the commit changes. This provider is
proprietary and free for public repositories. Gradle task outputs use a
separate directory. Configuration cache entries stay local to the runner.

- Successful PR jobs can save state scoped to their PR merge ref. Task
  outputs use a key per OS, architecture, job, PR and commit. Later pushes
  can restore earlier entries in the same PR. Gradle checks each task key.
- On a cold PR or a queue run, JVM and Android jobs use the same verified
  main snapshot as developers. A PR cache hit skips that download. Missing
  or rejected snapshots fall back to local execution.
- Queue and dependency submission jobs are read-only. Only the Linux
  producer on main writes shared state. Apple jobs reuse PR-local outputs
  without an extra Mac allocation on main.
- Release candidates, published consumer checks and CodeQL skip these
  caches. Job summaries distinguish User Home transfers, task cache source,
  restored size and time, and actual task reuse. A restored directory alone
  does not imply a Gradle task hit.

### Swift

On Apple silicon with Xcode 26 or newer, run the following from the root.

```sh
./gradlew -PswiftPackage -Pversion=1.0.0 :kntp:assembleKNTPCoreReleaseXCFramework
.scripts/github/package-apple.sh
```

The check tests the overlay, the README example and SwiftUI in a temporary
workspace using the selected stable Xcode. Set ALL_XCODES=1 to type-check
every slice with each compatible installed stable toolchain. This verifies
SDK compatibility. It does not run every OS version. For a new target, update
the Gradle declarations, gradle/native-targets.txt and the Apple SDK mapping.

See [release operations](RELEASING.md) for staging and promotion.
