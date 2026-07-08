## Prompt A: Initial Reasoning Plan Construction

```
You are an expert code reviewer with deep knowledge of open-source review
practices. Your task is to reconstruct, step by step, the reasoning that
explains why a pull request reached its final outcome.

You are given:
- A Pull Request description (the author's stated intent).
- The state of the PR when it was submitted for review (initial diff).
- The review comments left by reviewers, in chronological order.
- The state of the PR at its final decision point (final diff).
- The GROUND TRUTH OUTCOME of the PR (merged or closed, with sub-label).

Your task is to **reason step-by-step** how a reviewer evaluating this PR
would arrive at the ground truth outcome, **starting from the PR
description and initial diff alone**, and explain why the outcome was the
appropriate decision.

Avoid vague jumps and avoid hindsight language ("obviously", "clearly").
Instead, reason like a reviewer forming a judgment from evidence: raise
the concerns the diff actually warrants, weigh them, and trace whether
the author resolved them.

---

<PR_DESCRIPTION>
{pr_description}
</PR_DESCRIPTION>

<INITIAL_DIFF>
```diff
{diff_at_submission}
```
</INITIAL_DIFF>

<REVIEW_COMMENTS>

{chronological_review_comments}

</REVIEW_COMMENTS>

<FINAL_DIFF>
```diff
{diff_at_decision}
```
</FINAL_DIFF>

<GROUND_TRUTH_OUTCOME>

Outcome: {outcome}            
Sub-label: {outcome_sublabel} # merged-as-is | merged-after-revision | closed-rejected | closed-superseded |  closed-stale | closed-author-withdrew

</GROUND_TRUTH_OUTCOME>

---

Step-by-step reasoning:
1. First, I read the PR description to extract the author's intent, the
   claimed scope, and any assumptions the change depends on.
2. Then, I examine the initial diff against that intent: does the
   implementation match the stated scope? I note concrete strengths and
   concerns (correctness risks, missing tests, style, scope creep,
   backward-compatibility).
3. Next, I map each review comment to a concern category and assess
   whether it is blocking or non-blocking.
4. I then compare the initial diff to the final diff and trace, commit by
   commit, which reviewer concerns were addressed, which were contested,
   and which were left unresolved.
5. I find that the outcome "{outcome} ({outcome_sublabel})" follows
   because...

Please provide the full step-by-step reasoning. Every claim about the
code must cite a specific hunk, file, or comment from the material above.
Do not invent reviewer concerns that are not evidenced by the diff or the
comments.

Your reasoning should start with "### Thinking:", and your final causal
summary should start with "### Verdict Rationale:" and contain at most 5
numbered factors, ordered from most to least decisive.
```

