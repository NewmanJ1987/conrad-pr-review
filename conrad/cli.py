import sys
from pathlib import Path

import click
from rich.console import Console
from rich.markdown import Markdown

from conrad.github import GitHubClient
from conrad.analyzer import get_analyzer, BaseAnalyzer

console = Console()

@click.command()
@click.argument("pr", type=str)
@click.option("--commit", "-c", type=str, help="Optional specific commit SHA to analyze in depth.")
@click.option("--repo", "-r", type=str, help="GitHub repository in 'owner/repo' format (if not auto-detected).")
@click.option("--provider", "-p", type=click.Choice(["gemini", "openai", "anthropic"], case_sensitive=False), default="gemini", help="LLM provider to use.")
@click.option("--model", "-m", type=str, help="Specific LLM model to query.")
@click.option("--output", "-o", type=click.Path(), help="Parent directory for saved output. Creates a <pr>_<provider>[_<sha>] subfolder with analysis.md and prompt.md. If omitted, prints to terminal.")
@click.option("--dry-run", "-d", is_flag=True, help="Build the prompt but skip the LLM call. Prints or saves the prompt only.")
def main(pr: str, commit: str, repo: str, provider: str, model: str, output: str, dry_run: bool):
    """
    PR Chain-of-Thought Analyzer.

    PR can be a pull request number (e.g. '123') or a full pull request URL.
    """
    try:
        console.print(f"[bold blue]Initializing GitHub Client...[/bold blue]")
        gh_client = GitHubClient(repo=repo)

        owner, repo_name, pr_number = gh_client.resolve_repo(pr)
        console.print(f"Target repository: [green]{owner}/{repo_name}[/green], PR: [green]#{pr_number}[/green]")

        console.print("[bold blue]Retrieving Pull Request metadata...[/bold blue]")
        pr_meta = gh_client.get_pr_details(pr)

        commit_meta = None
        commit_diff = None
        if commit:
            console.print(f"[bold blue]Retrieving target commit details for {commit[:8]}...[/bold blue]")
            commit_meta, commit_diff = gh_client.get_commit_details(pr, commit)

        console.print("[bold blue]Retrieving PR code diff...[/bold blue]")
        if commit:
            base_sha = pr_meta.get("baseRefOid", "")
            pr_diff = gh_client.get_diff_up_to_commit(pr, base_sha, commit)
        else:
            pr_diff = gh_client.get_pr_diff(pr)

        prompt = BaseAnalyzer.build_prompt(
            pr_meta=pr_meta,
            pr_diff=pr_diff,
            commit_meta=commit_meta,
            commit_diff=commit_diff,
        )

        if dry_run:
            if output:
                folder_name = f"{pr_number}_prompt"
                if commit:
                    folder_name += f"_{commit[:8]}"
                out_dir = Path(output) / folder_name
                out_dir.mkdir(parents=True, exist_ok=True)
                (out_dir / "prompt.md").write_text(prompt, encoding="utf-8")
                console.print(f"\n[bold green]✓ Prompt written to {out_dir / 'prompt.md'}[/bold green]")
            else:
                console.print(prompt)
            return

        console.print(f"[bold blue]Running analysis using {provider.upper()}...[/bold blue]")
        analyzer = get_analyzer(provider, model_name=model)

        analysis_report = analyzer.analyze(prompt)

        if output:
            folder_name = f"{pr_number}_{provider}"
            if commit:
                folder_name += f"_{commit[:8]}"
            out_dir = Path(output) / folder_name
            out_dir.mkdir(parents=True, exist_ok=True)

            (out_dir / "analysis.md").write_text(analysis_report, encoding="utf-8")
            (out_dir / "prompt.md").write_text(prompt, encoding="utf-8")

            console.print(f"\n[bold green]✓ Analysis written to {out_dir / 'analysis.md'}[/bold green]")
            console.print(f"[bold green]✓ Prompt written to {out_dir / 'prompt.md'}[/bold green]")
        else:
            console.print("\n" + "=" * 40 + " ANALYSIS REPORT " + "=" * 40 + "\n")
            console.print(Markdown(analysis_report))
            console.print("\n" + "=" * 97 + "\n")
            
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}", err=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
