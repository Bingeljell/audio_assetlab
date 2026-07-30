# Repository Instructions

## Working approach

1. Think through each request before acting. If there is a materially better, safer, or simpler approach, explain it briefly and recommend it. Otherwise, proceed without unnecessary discussion.
2. Keep work within the user's requested scope. Preserve existing user changes and do not overwrite unrelated work.
3. Do not run destructive commands or delete data without the user's explicit permission.
4. Follow the repository's existing structure, conventions, and configuration. Keep project documentation in `/docs`.
5. Verify changes in proportion to their risk before handing them off or deploying them. Report any checks that could not be run.
6. Before using browser automation or taking control of a browser session, ask whether the user would prefer to handle that step. Do not open or control a browser until the user confirms. Prefer an authenticated CLI or API when it provides the same result more efficiently.

## Git workflow

7. At the start of each session, confirm the current branch and compare it with `main`. Once an upstream exists, check whether the local branch is current with it and report relevant drift.
8. Do major work on a dedicated branch. The normal workflow is: new branch → small logical commits → pull request → merge to `main`.
9. Minor documentation or maintenance changes may be made directly on the current branch only when the user has explicitly chosen that workflow.
10. Commit frequently in small, logical, reversible chunks.
11. Use `scripts/committer` for every commit and pass only the files intended for that commit.
12. Do not add LLM or AI co-author credits to commits, pull requests, or source files.
13. Do not rewrite published history, force-push, or bypass branch protections without explicit permission.

## Changelog

14. Update `/docs/changelog.md` for every code, feature, configuration, documentation, or behavior change.
15. Record unreleased work under `## Unreleased`, grouped beneath `### Added`, `### Changed`, `### Fixed`, `### Removed`, `### Deprecated`, or `### Security` headings as appropriate.
16. Use one bullet per notable change in this format:

    ``- `path/to/file`, `path/to/other-file` — High-level description.``

17. When preparing a release, move the applicable entries from `Unreleased` into a version heading formatted as `## X.Y.Z — YYYY-MM-DD`. Keep an empty `Unreleased` section at the top for subsequent work.
18. Multiple changelog bullets are encouraged when a change spans distinct concerns.

## Audio Asset Lab constraints

19. Keep model environments isolated and model weights, caches, virtual environments, and bulk generated candidates out of Git.
20. Preserve reproducibility and provenance for generated assets, including the generator/model, revision, prompts, seed, post-processing, source/output paths, and applicable license.
21. Prefer one-shot model execution so memory is released after generation. Do not download substantial model weights or install substantial dependencies without approval.
22. Preserve lossless WAV masters; consumer repositories should receive ordinary exported audio assets, not model runtimes.
