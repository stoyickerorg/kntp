# Merge policy

Run `.scripts/github/apply-ruleset.sh --check` from a trusted checkout to
compare repository merge settings and the two managed rulesets with GitHub.
After reviewing changes, run `.scripts/github/apply-ruleset.sh` as an admin
with an authenticated GitHub CLI. It updates only settings and named rulesets
that differ. It leaves unrelated rulesets and classic protections alone.

- `rulesets/main.json` requires rebase-only PRs, linear history, resolved
  discussions, CodeQL protection and passing checks. The merge queue tests
  changes against the latest main without requiring a branch update first.
- `rulesets/reviews.json` requires one approval. Everyone must use the queue.
  Neither ruleset allows bypasses.
- `merge-policy.json` allows four concurrent builds and rebases one PR at a time.
  Build and Static analysis run on each PR and merge group. The required
  `swift` check reports the Swift package probe from the Mac build or its
  successful retry. A missing probe result fails the check.

In the isolated [queue test](https://github.com/stoyickerorg/kntp/pull/37)
GitHub rewrote an up-to-date signed commit as an unsigned commit. Requiring
signed commits on the destination would conflict with rebase merging.

GitHub dismisses stale approvals when the reviewed diff changes, including
changes introduced by a new merge base. Last-push approval stays disabled.

## Mac runner allocation in the merge queue

The required `barrier-build` job waits for a successful Mac build. For a live
merge group, Build can request up to three more Mac jobs in sequence. Each
retry requires an unassigned, cancelled job with no steps and GitHub's
explicit hosted-runner acquisition error. A capacity notice alone is
insufficient. Manual cancellations, build errors and test failures do not
qualify. Missing evidence fails closed.

Four typical 15-minute allocation windows leave about an hour for checks
within the 120-minute queue timeout. GitHub controls actual wait times.
The separate recovery workflow handles PR and main runs only.
