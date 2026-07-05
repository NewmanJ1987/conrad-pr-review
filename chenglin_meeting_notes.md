Speaking with Chenglin — ideas to try:

## Proposed approach for Conrad

Train/evaluate the model using, per PR:
- The GitHub issue it addresses
- The PR description
- The code as originally submitted for review
- The final, merged version of the code (i.e. after review feedback was addressed)

**Ground truth / label:** whether the PR was merged or closed (rejected).

Any PR that was either merged or closed is a valid training example — we don't need to hand-pick "good" examples, the natural population of merged/closed PRs is the dataset.

## New idea: chain-of-thought reconstruction of the review process

Instead of (or in addition to) just predicting merged/closed, reconstruct the step-by-step edits the PR author must have made to get from the initial submitted code to the final merged code — then check whether that step sequence is coherent.

- Take the diff between submitted code and final code and decompose it into discrete steps (e.g. one step per logical change: fix bug X, rename variable, address reviewer comment Y).
- Feed the model the issue, PR description, and submitted code, and have it *generate* the step-by-step chain of thought toward the final code, rather than just being given the diff.
- "Make sense" needs a concrete definition — candidates: each step is a minimal, self-contained edit; the sequence is ordered the way a human would plausibly do it; the steps collectively explain every change in the diff (no unexplained deltas); the steps align with actual reviewer comments, where available.

## Open questions / edge cases

- **No linked issue:** some PRs don't have an associated GitHub issue. Need to decide how those are handled — drop them, or feed the model an empty/placeholder issue field?
- **No review feedback:** for PRs that were accepted and merged with no change requests, "submitted code" and "final code" are identical. Is that still a useful training example, or does it need to be treated differently from cases where the code changed during review?



