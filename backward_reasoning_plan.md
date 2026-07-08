# Implementation Plan: `backward-reasoning` Tool

We will implement a new tool called `backward-reasoning` inside the Conrad project. The tool will parse a PR's history (initial submission, review comments, and final state) to reconstruct the reviewer's rationale for merging or closing it.

---

## 🛠️ CLI Interface Specifications

We will register a new console script called `conrad-backward-reason`.

### CLI Arguments & Options:
- **`pr`** (Argument): PR number or full URL.
- **`--initial-sha`** (Option, Required): The commit SHA when the PR was submitted for first review.
- **`--last-sha`** (Option, Required): The last commit SHA before the PR was merged or closed.
- **`--pr-state`** (Option, Required, Choice: `merged-as-is`, `merged-after-revision`, `closed-rejected`): The final outcome and sub-label of the PR.
- **`--repo` / `-r`** (Option, Optional): GitHub repository in `owner/repo` format (if running outside local git repo or targeting a different repository).
- **`--output` / `-o`** (Option, Optional): Folder to write output (`prompt.md`). If omitted, prints the prompt to stdout.

---

## 🏗️ Execution Flow & Behavior

```mermaid
graph TD
    A[Start cli] --> D[Resolve owner/repo/PR]
    D --> E[Fetch PR metadata & description]
    E --> F[Fetch Diff 1: Base to initial-sha]
    F --> G[Fetch Diff 2: Base to last-sha]
    G --> H[Fetch Chronological Review Comments]
    H --> I[Load & Render conrad/prompts/backward-reasoning.md]
    I --> K[Save or Output Prompt Only]
```

### 1. GitHub CLI Integration (conrad/github.py)
We will add a new helper method to GitHubClient:
- **`get_chronological_comments(pr_input)`**:
  - Queries `gh api repos/{owner}/{repo}/pulls/{number}/reviews` to get the list of reviews, states, and review body comments.
  - Queries `gh api repos/{owner}/{repo}/pulls/{number}/comments` to get inline code review comments.
  - Queries `gh api repos/{owner}/{repo}/issues/{number}/comments` to get general issue/PR timeline comments.
  - Combines and sorts all items chronologically by `created_at` or `submitted_at`.
  - Formats each item: `[YYYY-MM-DD HH:MM] @user (author_association): comment_body`

*Note: For retrieving the diffs at submission and decision, we will reuse the existing **`get_diff_up_to_commit(pr_input, base_sha, target_sha)`** method by querying it with the PR's base SHA and the initial/last SHAs respectively.*

### 2. Prompt Construction & Formatting
We will read `conrad/prompts/backward-reasoning.md` and populate the template variables:
- `{pr_description}`: Stripped PR body/description.
- `{diff_at_submission}`: Cumulative diff from base SHA to `initial_sha`.
- `{chronological_review_comments}`: Formatted text list of reviews and comments.
- `{diff_at_decision}`: Cumulative diff from base SHA to `last_sha`.
- `{outcome}`: Main status (`merged` or `closed`), derived by parsing the `--pr-state` value (e.g., if it starts with `merged` or `closed`).
- `{outcome_sublabel}`: The full `--pr-state` value.

### 3. Integration into Packaging
We will add `"conrad-backward-reason=conrad.backward_reasoning_cli:main"` to the `entry_points` in `setup.py`.

---

## 📝 Proposed Files to Edit / Create

1. **Modify setup.py**: Add the new console script.
2. **Modify conrad/github.py**: Add the `get_chronological_comments` method.
3. **Create conrad/backward_reasoning_cli.py**: Handles command-line arguments, calls GitHub API, loads the template, constructs the prompt, invokes the selected analyzer, and outputs the result.
