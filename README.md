# Conrad: PR Chain-of-Thought Analyzer

`conrad` is a CLI tool that retrieves PR context (description, diff, files changed) using the GitHub CLI (`gh`) and performs a "chain-of-thought" analysis to reconstruct the developer's thought process, architectural choices, and step-by-step reasoning.

## Prerequisites

1. **GitHub CLI (`gh`)**: Ensure the `gh` CLI is installed and authenticated.
   ```bash
   gh auth status
   ```
2. **Python**: Python 3.8+ is required.

---

## Installation

To install `conrad` in editable mode:

```bash
pip install -e .
```

If using your specific virtual environment:
```bash
/Users/n_thurai/.pyenv/versions/env_conrad/bin/pip install -e .
```

---

## Configuration

Set the environment variable for your chosen LLM provider. By default, Conrad uses Gemini.

* **Gemini (Default)**:
  ```bash
  export GEMINI_API_KEY="your-api-key"
  # or GOOGLE_API_KEY
  ```
* **OpenAI (Optional)**:
  ```bash
  export OPENAI_API_KEY="your-api-key"
  ```
* **Anthropic (Optional)**:
  ```bash
  export ANTHROPIC_API_KEY="your-api-key"
  ```

*Note: If you use OpenAI or Anthropic, make sure to install their corresponding python library (`pip install openai` or `pip install anthropic`).*

---

## Usage

### Basic Usage
To analyze a PR using the current directory's git repository and standard Gemini model:
```bash
conrad-analyze 123
```

### From Outside a Git Directory
If not in a git repo, you can pass the full PR URL:
```bash
conrad-analyze https://github.com/google/jax/pull/123
```
Or specify the repository using `--repo`:
```bash
conrad-analyze 123 --repo google/jax
```

### In-Depth Commit Analysis
To analyze a specific commit within a PR to see what thought process went into that exact change step:
```bash
conrad-analyze 123 --commit a1b2c3d
```

### Choosing a Different LLM Provider
Use `--provider` (or `-p`) and optionally `--model` (or `-m`):
```bash
conrad-analyze 123 --provider openai --model gpt-4o
```
```bash
conrad-analyze 123 --provider anthropic --model claude-3-5-sonnet-latest
```

### Saving Output to a Directory
Pass a parent directory with `--output` (or `-o`). Conrad creates a subfolder containing:

- `analysis.md` — the chain-of-thought report
- `prompt.md` — the exact prompt sent to the LLM

The subfolder is named `<pr>_<provider>` (or `<pr>_<provider>_<sha>` when `--commit` is used):

```bash
# saves to ./results/123_gemini/
conrad-analyze 123 --output results

# saves to ./results/123_openai_a1b2c3d4/
conrad-analyze 123 --provider openai --commit a1b2c3d --output results
```

### Dry Run (Prompt Only)
Use `--dry-run` (or `-d`) to build the prompt without calling the LLM. Useful for inspecting what gets sent to the model.

```bash
# prints the prompt to the terminal
conrad-analyze 123 --dry-run

# saves prompt to ./results/123_prompt/prompt.md (no LLM call)
conrad-analyze 123 --dry-run --output results

# saves prompt to ./results/123_prompt_a1b2c3d4/prompt.md
conrad-analyze 123 --dry-run --commit a1b2c3d --output results
```

---

## Backward Reasoning Prompt Builder

`conrad-backward-reason` builds the prompt used to reconstruct why a PR reached its
final outcome, from its description, initial/final diffs, and chronological review
comments. It only builds and saves the prompt — it does not call an LLM.

```bash
conrad-backward-reason 123 --initial-sha abc1234 --last-sha def5678 --pr-state merged-as-is
```

Output is saved to `<pr_number>_<initial_sha>_<last_sha>/prompt.md`.

Pass `--no-comments` to skip fetching review comments entirely and build the
prompt from `conrad/prompts/backward-reasoning-no-comment.md` instead, which
omits the `{chronological_review_comments}` slot. In this mode the output is
saved as `prompt-no-comment.md` instead of `prompt.md`:

```bash
conrad-backward-reason 123 --initial-sha abc1234 --last-sha def5678 --pr-state merged-as-is --no-comments
```

### Template format (`conrad/prompts/backward-reasoning.md`)

The template is a single fenced code block containing the reusable prompt, with
`{placeholder}` tokens that get filled in with real data. `conrad-backward-reason`
substitutes these placeholders and writes the fenced block's contents to `prompt.md`.

| Slot | Source | Notes |
|---|---|---|
| `{pr_description}` | PR body at creation | Strip templates/boilerplate |
| `{diff_at_submission}` | `git diff merge-base..first_review_commit` | Your merge-base disambiguation logic applies here |
| `{chronological_review_comments}` | Review API, ordered by timestamp | Include author role (maintainer vs drive-by) if available |
| `{diff_at_decision}` | Diff at merge commit or last commit before close | For closed PRs this may equal the initial diff |
| `{outcome}` / `{outcome_sublabel}` | PR state + close reason | Sub-label is essential; without it, closed-stale PRs poison the distillation |
