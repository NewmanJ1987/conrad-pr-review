# PR Analysis: Add Secret Key Validation Rule

**Repository:** bruin-data/bruin (inferred)
**Commit:** `33980f70cec2934de09e2ddadbf1d894fdcee736`
**PR Title:** Add secret key validation rule

---

## 1. Summary of Intent

This PR introduces a new lint rule that enforces a required `key` attribute on secret mappings defined in pipeline assets. Before this change, a `secrets` block in an asset definition could omit the `SecretKey` field entirely — a configuration that would almost certainly cause a silent runtime failure (the secret can't be resolved or injected with no key to look it up by). The fix catches this misconfiguration at lint/validation time, surfacing it as a **Critical** error before the pipeline ever runs.

In short: **the PR closes a gap where an incomplete secret mapping was accepted silently**.

---

## 2. Chain of Thought & Logical Sequence

The developer's progression follows a classic, disciplined TDD-adjacent pattern for adding a new lint rule to an existing framework. Here is the reconstructed sequence:

### Step 1 — Identify the gap

The developer (or a user report) noticed that `pipeline.SecretMapping` has two fields: `SecretKey` (the key used to look up the secret in the secrets store) and `InjectedKey` (the name under which it's injected into the environment). Of these two, `SecretKey` is semantically mandatory — without it, the system has no way to retrieve the secret. `InjectedKey` may have a sensible default (e.g., same as `SecretKey`) but `SecretKey` cannot be inferred. Yet no lint rule was checking for its absence.

### Step 2 — Define the error message constant (`rules.go`)

Before writing any logic, the developer added a new string constant:

```go
secretMappingKeyMustExist = "Secrets must have a `key` attribute"
```

This is consistent with the project's convention of centralising all human-readable validation messages as package-level constants, keeping them out of the validation function bodies and making them reusable in tests without string duplication.

### Step 3 — Implement the validator function (`rules.go`)

With the constant in place, the developer wrote `EnsureSecretMappingsHaveKeyForASingleAsset`. The function signature matches every other asset-level validator in the codebase:

```go
func EnsureSecretMappingsHaveKeyForASingleAsset(
    ctx context.Context,
    p *pipeline.Pipeline,
    asset *pipeline.Asset,
) ([]*Issue, error)
```

The logic is deliberately simple:
- Iterate over `asset.Secrets` (a `[]pipeline.SecretMapping`).
- For each entry, check `strings.TrimSpace(m.SecretKey) == ""` — guarding against both empty strings and whitespace-only values.
- Append an `Issue` pointing at the offending asset if the check fails.

The function never returns an error (only `nil`), which is correct: this is a deterministic structural check with no I/O or external calls.

### Step 4 — Register the rule in the rule list (`list.go`)

The new validator only takes effect when registered. The developer inserted a `SimpleRule` struct into the `GetRules(...)` slice, placed logically after the existing `EnsureTypeIsCorrectForASingleAsset` rule and before the `acyclic-pipeline` rule:

```go
&SimpleRule{
    Identifier:       "secret-mapping-key-exists",
    Fast:             true,
    Severity:         ValidatorSeverityCritical,
    AssetValidator:   EnsureSecretMappingsHaveKeyForASingleAsset,
    ApplicableLevels: []Level{LevelAsset},
},
```

Key choices here:
- **`Fast: true`** — no I/O, no network, pure in-memory check; correctly flagged as fast.
- **`ValidatorSeverityCritical`** — a missing secret key is not a warning; a pipeline with this misconfiguration will fail at runtime, so Critical is the right severity.
- **`LevelAsset`** — this is a per-asset check, not a pipeline-level check, consistent with other secret/type validators.

### Step 5 — Write tests (`rules_test.go`)

The developer added `TestEnsureSecretMappingsHaveKeyForASingleAsset` following the project's table-driven test pattern exactly. Two cases are covered:

| Case | Input | Expected Output |
|---|---|---|
| `secret without key returns issue` | `SecretKey: ""`, `InjectedKey: "SENTRY_DSN"` | One `Issue` with `secretMappingKeyMustExist` description |
| `all secrets have keys` | Two mappings, both with non-empty `SecretKey` | Empty `[]*Issue{}` |

The test correctly uses `t.Parallel()` at both the suite and subtest level, consistent with the rest of the test file.

---

## 3. Key Design Decisions

### `strings.TrimSpace` instead of a bare `== ""`

The check uses `strings.TrimSpace(m.SecretKey) == ""` rather than just `m.SecretKey == ""`. This is a deliberate defensive choice: a `SecretKey` value of `"   "` (whitespace only) would pass the bare equality check but is functionally equivalent to an empty key. Using `TrimSpace` catches both cases with no extra complexity.

### Severity: Critical (not Warning)

The developer chose `ValidatorSeverityCritical` rather than, say, `ValidatorSeverityWarning`. This is semantically correct: a missing `SecretKey` is not advisory — the pipeline **cannot** function with it. Treating it as a warning would risk it being dismissed or suppressed (which the `excludeWarnings` parameter in `GetRules` suggests is a real possibility).

### `InjectedKey` is not validated

The second field, `InjectedKey`, is not checked for emptiness. This is intentional: it's plausible that `InjectedKey` can default to `SecretKey` at runtime if absent, or that a blank `InjectedKey` has a defined behaviour. The developer correctly scoped the rule to only what they know is always required.

### Rule identifier uses kebab-case

The identifier `"secret-mapping-key-exists"` follows the existing naming convention (e.g., `"acyclic-pipeline"`, presumably others like `"asset-type-is-correct"`). This matters for users who reference rules by ID in configuration or suppression lists.

---

## 4. Detailed Code Walkthrough

### `rules.go` — Constant

```go
secretMappingKeyMustExist = "Secrets must have a `key` attribute"
```

Sits in the `const` block alongside other validation messages. The backtick-quoted `` `key` `` in the message text is intentional — it mirrors the YAML/config key name the user would see in their asset definition, making the error message immediately actionable.

### `rules.go` — Validator function

```go
func EnsureSecretMappingsHaveKeyForASingleAsset(ctx context.Context, p *pipeline.Pipeline, asset *pipeline.Asset) ([]*Issue, error) {
    issues := make([]*Issue, 0)

    for _, m := range asset.Secrets {
        if strings.TrimSpace(m.SecretKey) == "" {
            issues = append(issues, &Issue{
                Task:        asset,
                Description: secretMappingKeyMustExist,
            })
        }
    }

    return issues, nil
}
```

- `make([]*Issue, 0)` — initialises a non-nil empty slice, which is important: callers likely use `len(issues) == 0` rather than `issues == nil` to check for a clean result.
- `Task: asset` — the `Issue` struct's `Task` field is set to the whole asset, giving the lint reporter enough context to display which asset has the problem.
- No `Description` on the `Issue` beyond the message constant — no per-occurrence detail is needed since the issue is uniform (any empty key has the same fix).

### `list.go` — Rule registration

```go
&SimpleRule{
    Identifier:       "secret-mapping-key-exists",
    Fast:             true,
    Severity:         ValidatorSeverityCritical,
    AssetValidator:   EnsureSecretMappingsHaveKeyForASingleAsset,
    ApplicableLevels: []Level{LevelAsset},
},
```

The placement between `EnsureTypeIsCorrectForASingleAsset` and `acyclic-pipeline` suggests the developer grouped it with other structural asset-property checks (type correctness, secret correctness) before moving on to graph-level checks (acyclicity). This is logical ordering, not just insertion convenience.

### `rules_test.go` — Test coverage

The "all secrets have keys" case is worth examining closely:

```go
asset: &pipeline.Asset{
    Secrets: []pipeline.SecretMapping{
        {SecretKey: "GCP", InjectedKey: "GCP"},
        {SecretKey: "SENTRY_DSN", InjectedKey: ""},  // InjectedKey empty — intentionally OK
    },
},
want: []*Issue{},
```

The second mapping has an empty `InjectedKey`, which is deliberately included to confirm that an empty `InjectedKey` does **not** trigger a validation issue. This acts as a negative test for the non-validated field, preventing future readers from wondering whether both fields are checked.

---

## 5. Insights & Potential Edge Cases

### Missing: whitespace-only key test case

The implementation correctly uses `strings.TrimSpace`, but the tests only cover `SecretKey: ""` (empty string). A test case with `SecretKey: "   "` (whitespace only) would more completely document and verify the `TrimSpace` behaviour. As-is, the intent is present in the code but not captured in the tests.

### Missing: nil/empty `asset.Secrets` slice

There is no explicit test for an asset with no secrets at all (`Secrets: nil` or `Secrets: []pipeline.SecretMapping{}`). However, a `range` over a nil slice in Go is a no-op, so the function is correct — it just isn't explicitly tested. Adding an `"asset with no secrets returns no issues"` case would serve as documentation.

### One issue per offending secret, not one issue total

If an asset has three secrets, two of which are missing keys, the current implementation appends two separate `Issue` entries. This is probably the correct and expected behaviour (matching the pattern of other multi-item validators in the codebase), but it's worth noting: a user could see multiple `secretMappingKeyMustExist` issues for the same asset.

### Severity escalation is permanent

Because this is registered as `ValidatorSeverityCritical` and the `excludeWarnings` path only suppresses warnings, there is no way for a user to suppress or downgrade this rule without modifying source code or adding a suppression mechanism at a higher level. This is intentional and appropriate — but worth flagging for operators who manage legacy pipelines that might have incomplete secret mappings and need a migration window.

### No pipeline-level context used

The `p *pipeline.Pipeline` parameter is received but not used. This is consistent with other single-asset validators in the codebase, where the pipeline context is threaded through for interface conformance but not always needed at the asset level.

---

## Summary Table

| File | Change | Purpose |
|---|---|---|
| `rules.go` | New constant `secretMappingKeyMustExist` | Centralised, reusable error message |
| `rules.go` | New function `EnsureSecretMappingsHaveKeyForASingleAsset` | Core validation logic |
| `list.go` | New `SimpleRule` entry | Wires the validator into the lint pipeline |
| `rules_test.go` | New `TestEnsureSecretMappingsHaveKeyForASingleAsset` | Verifies both the failing and passing paths |
