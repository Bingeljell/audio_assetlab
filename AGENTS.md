# Repository Instructions

## Working approach

1. Think through each request before acting. If there is a materially better, safer, or simpler approach, explain it briefly and recommend it. Otherwise, proceed without unnecessary discussion.
2. Keep work within the user's requested scope. Preserve existing user changes and do not overwrite unrelated work.
3. Do not run destructive commands or delete data without the user's explicit permission.
4. Follow the repository's existing structure, conventions, and configuration. Keep project documentation in `/docs`.
5. Verify changes in proportion to their risk before handing them off or deploying them. Report any checks that could not be run.

## Git workflow

6. At the start of each session, confirm the current branch and compare it with `main`. Once an upstream exists, check whether the local branch is current with it and report relevant drift.
7. Do major work on a dedicated branch. The normal workflow is: new branch → small logical commits → pull request → merge to `main`.
8. Minor documentation or maintenance changes may be made directly on the current branch only when the user has explicitly chosen that workflow.
9. Commit frequently in small, logical, reversible chunks.
10. Use `scripts/committer` for every commit and pass only the files intended for that commit.
11. Do not add LLM or AI co-author credits to commits, pull requests, or source files.
12. Do not rewrite published history, force-push, or bypass branch protections without explicit permission.

## Changelog

13. Update `/docs/changelog.md` for every code, feature, configuration, documentation, or behavior change.
14. Use one line per notable change in this format:

    `YYYY-MM-DD > Added|Changed|Fixed|Removed > path/to/file[, path/to/other-file] > High-level description`

15. Multiple changelog lines are encouraged when a change spans distinct concerns.

## Audio Asset Lab constraints

16. Keep model environments isolated and model weights, caches, virtual environments, and bulk generated candidates out of Git.
17. Preserve reproducibility and provenance for generated assets, including the generator/model, revision, prompts, seed, post-processing, source/output paths, and applicable license.
18. Prefer one-shot model execution so memory is released after generation. Do not download substantial model weights or install substantial dependencies without approval.
19. Preserve lossless WAV masters; consumer repositories should receive ordinary exported audio assets, not model runtimes.
