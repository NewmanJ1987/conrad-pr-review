## Design decisions carried over from ConRAD E.1

1. **Pre-filled conclusion (their step 5 trick).** The outcome is baked
   into the final scaffold step, so the model writes steps 1–4 to make it
   land. This is the "backward" mechanism.
2. **Anti-hindsight instruction.** Their "detective" framing, adapted.
   Forces elimination-style reasoning instead of teleology.
3. **Evidence rule.** Borrowed from their Exemplar Guardian prompt
   ("every aspect must be grounded"). This is your main defense against
   the confabulation failure mode.
4. **Disguise option (their function-localization trick).** If distilled
   plans sound too much like answer-justification, soften the ground
   truth block: replace "GROUND TRUTH OUTCOME" with "A strong prior
   exists that this PR was {outcome}; give special attention to evidence
   consistent with this outcome." Compare the register of outputs both
   ways.

## Known risks to test early

- **Outcome noise:** closed ≠ bad code. Filter or stratify by sub-label
  before trusting any distilled plan from a closed PR.
- **Comment leakage:** review comments partially *contain* the answer
  (a reviewer saying "this breaks X" is the reasoning, pre-written). Try
  an ablation with <REVIEW_COMMENTS> withheld from steps 1–2 and only
  introduced at step 3, to force the model to independently surface
  concerns first — then measure overlap with real reviewer concerns.
  That overlap is itself a faithfulness signal ConRAD never measured.
- **Merged-after-revision vs merged-as-is:** these produce very different
  reasoning shapes; keep them separate in any downstream few-shot use.