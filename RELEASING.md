# Release operations

Only use these manual workflows from protected main. No tag push starts a
release. Keep main quiet between candidate preparation and promotion.
Use a sandbox repository and staging registry to rehearse before going live.
The production workflows deliberately restrict the owner and repository.
Replace those constants and registry endpoints in the sandbox first.

## One-time setup

- Verify namespace ownership for `io.github.stoyickerorg.kntp`, a published
  PGP public key and its full fingerprint. Protect version tags from
  modification and deletion. Allow release creation by GitHub Actions.
- Restrict both GitHub environments to main. In `release-review`, set
  RELEASE_APP_CLIENT_ID for a private organization App with Actions OIDC
  token issuance configured for the candidate workflow. Grant only contents
  and pull request write on this repository. The App opens a PR for review.
- Require production environment approval. Configure SIGNING_FINGERPRINT
  as a variable and SIGNING_KEY (ASCII armor), SIGNING_PASSWORD, CENTRAL_USER
  and CENTRAL_PASSWORD (Portal token pair) as production secrets.
  Keep credentials out of Gradle and the candidate build.

## Prepare a reviewed release candidate

1. Merge release notes in `changelog/X.Y.Z`. Replace inherited upstream
   notes if reusing a version. Check that the tag and coordinates are unused.
2. Run **Prepare a reviewed release candidate** with that version. It tests
   all platforms, checks each installed compatible Xcode, builds one binary,
   stages the Maven repository on the Mac and compiles a separate consumer.
   The unsigned artifacts expire after 14 days. The release PR records the
   source, run and SHA-256 digests and pins the Swift binary URL.
3. Review the release record and manifest and merge through the normal queue.
   Until promotion, the new URL on main will not resolve. Consumers should
   use released tags. Use the local Swift instructions in CONTRIBUTING.md
   for development.

## Publish reviewed Maven and Swift packages

Run **Publish reviewed Maven and Swift packages** on the merged commit.
Leave deployment empty for the first attempt. Before approving production,
check the source, artifact attestations, version, changelog and current main.
The workflow rejects unrelated changes and uses the reviewed artifact bytes.
It signs the staged Maven files, waits for Central validation, uploads a draft
GitHub release, publishes and checks the public ZIP, then promotes Central.
Clean jobs check the public Maven coordinate and Swift tag.

## Recovery

- Missing Mac, expired candidate, changed source or checksum mismatch before
  publication — prepare a fresh candidate and review its PR again.
- After upload, save the deployment UUID from the job summary. If an upload
  times out, inspect the Portal for the deployment named with the version and
  release record digest before trying anything else.
- Resume the same promotion run on the same commit with the deployment UUID
  using manual dispatch while main is unchanged. Existing assets must match.
  A validated deployment can be promoted after fixing a GitHub outage.
  A publishing or published deployment must never be uploaded again.
- If Central rejects the bundle, inspect its validation errors. If either
  channel is already public, never replace its bytes or move its tag.
  Resolve public defects with a patch release. If only consumer checks failed,
  check indexing and rerun those jobs alone.
