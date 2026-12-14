# Issue Reconciliation prototype

Issue Reconciliation checks whether a PR addresses an open issue in the same repository. It posts an advisory comment during normal CI and review. The PR author or maintainer reviews the evidence and decides whether to add a link. This is the first slice of [issue #423](https://github.com/githubnext/agentics/issues/423). The companion runs independently of [Repo Assist](repo-assist.md).

## Try it on a fork

1. Enable Actions and Issues on the fork. Configure the `COPILOT_GITHUB_TOKEN` Actions secret using the [gh-aw Copilot setup](https://github.github.com/gh-aw/reference/engines/copilot/).
2. With the prototype branch checked out, install the workflow in the fork using the source and compiler. The `workflows/` directory holds the reusable sample. The `.github/workflows/` copy and its generated lock file activate it.

   ```bash
   gh extension install github/gh-aw
   cp workflows/issue-reconciliation.md .github/workflows/issue-reconciliation.md
   gh aw compile issue-reconciliation --strict
   ```

3. Commit the installed source and lock to the fork's default branch. Open an issue with a concrete symptom and a reproduction. From a branch in the same fork, open a PR that fixes it and adds a regression test. Give the issue and PR a distinctive shared identifier, such as the name of the affected function. Omit the closing link initially so the prototype can suggest one.
4. Check the Actions run and the PR conversation. Try pushing another commit that removes the fix. A successful reevaluation should replace the original advice with the current result. Try a second PR with no relevant change. It should have no advisory.

## How it works

- Opening, updating, reopening, editing, or marking a same-repository PR ready for review triggers analysis. Newer events supersede in-flight runs for the same PR. External-fork PRs are outside this prototype's automatic coverage.
- A read-only pre-step considers up to 100 open issues, 30 changed files, and 2,400 characters per patch. It excludes existing closing links and ranks issues by shared words in the report, PR description, paths, and diff. It submits up to ten candidates to the agent. It also fetches available check-run results at the PR head, which can be empty when CI is still running.
- The agent compares reported behavior with the patch and cites code or test assertions. An advisory can contain up to three findings. A possible full fix on a PR targeting the default branch can warrant a closing link. Partial fixes and changes targeting other branches get plain references. GitHub handles issue closure when an authorized user adds a closing link and the PR merges into the default branch. [GitHub issue-linking rules](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)
- Safe outputs can update a single advisory on the triggering PR. The publisher verifies that the PR is open and that the head, base, title, body, and draft state still match the triggering event. An earlier advisory includes its analyzed commit so readers can see which revision it covers. The workflow uses API data and leaves test execution to CI.

Bounded keyword retrieval can miss older issues or reports that use different vocabulary. Very large diffs can hide relevant evidence. Refreshing after a CI run finishes, explicit dismissal tracking, historical backfill, and the Repo Assist integration are future work. For a pilot, record true and false matches from known historical examples, the time to an advisory, and model cost from workflow logs.

## Local validation

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
gh aw compile workflows/issue-reconciliation.md --strict
```

The unit tests exercise the collector without network access. The manual test on a fork exercises Copilot, the comment publisher, and GitHub's merge-time behavior.
