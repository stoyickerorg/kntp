# Merge policy

The **Apply repository settings** workflow applies the latest main policy
when the policy, rulesets, workflow or reconciliation code changes on main.
Run it manually on main to retry or restore settings after a manual edit.

Before merging, set the Actions secret `REPOSITORY_ADMIN_TOKEN` to a
fine-grained token owned by an administrator, scoped to this repository
with **Administration: Read and write**. The built-in token cannot change
repository settings. Review workflow and script changes carefully since
they can use this credential. Rotate the secret before the token expires.

Run `.scripts/github/apply-ruleset.sh --check` from a trusted checkout to
compare repository merge settings and the two managed rulesets with GitHub.
To apply manually, run `.scripts/github/apply-ruleset.sh` as an admin
with an authenticated GitHub CLI. It updates only settings and named rulesets
that differ. It leaves unrelated rulesets and classic protections alone.

- `rulesets/main.json` requires rebase-only PRs, linear history, resolved
  discussions, CodeQL protection and passing checks. The merge queue tests
  changes against the latest main without requiring a branch update first.
- `rulesets/reviews.json` requires one approval. Everyone must use the queue.
  Neither ruleset allows bypasses.
- `merge-policy.json` allows four concurrent builds and rebases one PR at a time.
  Each PR and queue group must pass formatting and automation tests, CodeQL,
  and the affected platform checks. The final job compares the complete plan
  with job results. Apple changes require the Swift probe on the same Mac.
  If allocation fails, investigate and rerun manually. Queue membership may
  need to be restored after a failure.

In the isolated [queue test](https://github.com/stoyickerorg/kntp/pull/37)
GitHub rewrote an up-to-date signed commit as an unsigned commit. Requiring
signed commits on the destination would conflict with rebase merging.

GitHub dismisses stale approvals when the reviewed diff changes, including
changes introduced by a new merge base. Last-push approval stays disabled.
