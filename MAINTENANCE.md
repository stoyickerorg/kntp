# Recurring compatibility review

Dependabot checks Gradle and Actions weekly. The Apple compatibility workflow
runs manually on the latest macOS image. Use the checks below to decide when
an upstream change makes an upgrade possible or a workaround unnecessary.

## Review checks

- Compare the [CodeQL Kotlin support range](https://codeql.github.com/docs/codeql-overview/supported-languages-and-frameworks/)
  with the catalog. When it covers the build compiler, test extraction without
  the Kotlin and AGP overrides in the static analysis workflow. Verify the
  analysis includes Kotlin sources before proposing removal.
- Compare [Kotlin targets](https://kotlinlang.org/docs/native-target-support.html)
  and release notes with [our target policy](COMPATIBILITY.md). For new targets,
  check native dependency variants, networking, test runners and publication.
  Flag removals and changed minimums for review.
- Inspect stable Compose and Material releases for every iOS sample architecture.
  Check the resolved Gradle graph, transitive upgrades, Dependabot alerts and
  failed update PRs. Check ktlint releases and the executable checksum.
- Check [Swift export](https://kotlinlang.org/docs/native-swift-export.html)
  against the public SwiftPM tests and deployment floors. Verify native Duration,
  optional values, default arguments, variadic calls, async reads and packaging
  on all supported Apple targets before removing adapters.
- Review [runner images](https://github.com/actions/runner-images/releases),
  Xcode availability, simulator runtimes, action runtimes and recent CI failures.
  Compare the latest image with the pinned Apple build image and check for
  deprecations. Inspect dependency submission runs and the resulting graph.
- Check whether GitHub can preserve verified signatures through rebase queues.
  Keep [merge policy](.github/MERGING.md) intact unless verified on a test branch.
  Flag changes to Gradle signing support without accessing release credentials.

Report actionable changes with upstream links, affected files and a validation
plan. Link existing issues or PRs instead of duplicating them. Keep one topic
per proposed PR. Do not retain completed tasks here.
