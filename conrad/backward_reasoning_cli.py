import sys
from pathlib import Path
import click
from rich.console import Console

from conrad.github import GitHubClient

console = Console()

@click.command()
@click.argument("pr", type=str)
@click.option("--initial-sha", type=str, required=True, help="The commit SHA when the PR was submitted for first review.")
@click.option("--last-sha", type=str, required=True, help="The last commit SHA before the PR was merged or closed.")
@click.option(
    "--pr-state",
    type=click.Choice([
        "merged-as-is",
        "merged-after-revision",
        "closed-rejected"
    ], case_sensitive=False),
    required=True,
    help="The final outcome and sub-label of the PR."
)
@click.option("--repo", "-r", type=str, help="GitHub repository in 'owner/repo' format (if not auto-detected).")
@click.option("--output", "-o", type=click.Path(), help="Parent directory for saved output (defaults to current directory). Creates a <pr_number>_<initial_sha>_<end_sha> subfolder with prompt.md.")
@click.option("--no-comments", is_flag=True, default=False, help="Ignore review comments and use the backward-reasoning-no-comment template.")
def main(pr: str, initial_sha: str, last_sha: str, pr_state: str, repo: str, output: str, no_comments: bool):
    """
    PR Backward Reasoning Prompt Builder.

    Reconstructs the prompt that explains why a pull request reached its
    final outcome (outcome and sub-label) starting from the initial diff.
    This tool builds the prompt and prints or saves it, without calling an LLM.
    """
    try:
        console.print("[bold blue]Initializing GitHub Client...[/bold blue]")
        gh_client = GitHubClient(repo=repo)

        owner, repo_name, pr_number = gh_client.resolve_repo(pr)
        console.print(f"Target repository: [green]{owner}/{repo_name}[/green], PR: [green]#{pr_number}[/green]")

        console.print("[bold blue]Retrieving Pull Request metadata...[/bold blue]")
        pr_meta = gh_client.get_pr_details(pr)
        pr_description = pr_meta.get("body", "No description provided.")
        base_sha = pr_meta.get("baseRefOid", "")
        if not base_sha:
            raise ValueError("Could not retrieve the base commit SHA (baseRefOid) for the PR.")

        console.print(f"[bold blue]Retrieving diff at submission (base to {initial_sha[:8]})...[/bold blue]")
        diff_at_submission = gh_client.get_diff_up_to_commit(pr, base_sha, initial_sha)

        console.print(f"[bold blue]Retrieving diff at decision (base to {last_sha[:8]})...[/bold blue]")
        diff_at_decision = gh_client.get_diff_up_to_commit(pr, base_sha, last_sha)

        chronological_review_comments = None
        if not no_comments:
            console.print("[bold blue]Retrieving chronological review comments...[/bold blue]")
            chronological_review_comments = gh_client.get_chronological_comments(pr)

        # Map pr-state to outcome and outcome_sublabel
        outcome_sublabel = pr_state.lower()
        if outcome_sublabel.startswith("merged"):
            outcome = "merged"
        elif outcome_sublabel.startswith("closed"):
            outcome = "closed"
        else:
            outcome = outcome_sublabel

        # Read template
        prompts_dir = Path(__file__).parent / "prompts"
        template_name = "backward-reasoning-no-comment.md" if no_comments else "backward-reasoning.md"
        template_path = prompts_dir / template_name
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found at {template_path}")
        
        template = template_path.read_text(encoding="utf-8")

        # Only substitute inside the outer fenced prompt block (see README.md).
        # The block itself contains nested ```diff fences, so grab everything
        # between the first and last ``` rather than splitting on every ```.
        start = template.index("```") + 3
        end = template.rindex("```")
        prompt = template[start:end].strip("\n")

        # Safely substitute placeholders (to avoid issues with curly braces in code diffs)
        prompt = prompt.replace("{pr_description}", pr_description)
        prompt = prompt.replace("{diff_at_submission}", diff_at_submission)
        if chronological_review_comments is not None:
            prompt = prompt.replace("{chronological_review_comments}", chronological_review_comments)
        prompt = prompt.replace("{diff_at_decision}", diff_at_decision)
        prompt = prompt.replace("{outcome}", outcome)
        prompt = prompt.replace("{outcome_sublabel}", outcome_sublabel)

        folder_name = f"{pr_number}_{initial_sha[:8]}_{last_sha[:8]}"
        parent_dir = Path(output) if output else Path(".")
        out_dir = parent_dir / folder_name
        out_dir.mkdir(parents=True, exist_ok=True)
        output_filename = "prompt-no-comment.md" if no_comments else "prompt.md"
        (out_dir / output_filename).write_text(prompt, encoding="utf-8")
        console.print(f"\n[bold green]✓ Prompt written to {out_dir / output_filename}[/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}", err=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
