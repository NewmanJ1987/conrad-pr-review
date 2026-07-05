import re
import subprocess
import json
from typing import Dict, List, Optional, Tuple

class GitHubClient:
    def __init__(self, repo: Optional[str] = None):
        """
        Initialize the GitHub client.
        :param repo: Optional repository in 'owner/repo' format.
        """
        self.repo = repo

    def run_gh(self, args: List[str]) -> str:
        """Helper to run a gh CLI command and return its stdout."""
        cmd = ["gh"] + args
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return result.stdout
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip() if e.stderr else str(e)
            raise RuntimeError(f"GitHub CLI command failed: {' '.join(cmd)}\nError: {error_msg}")

    def resolve_repo(self, pr_input: str) -> Tuple[str, str, str]:
        """
        Parse PR input and resolve repo owner, name, and PR number.
        Returns: (owner, repo_name, pr_number)
        """
        # Try parsing as a URL
        url_match = re.match(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)", pr_input)
        if url_match:
            owner, name, num = url_match.groups()
            self.repo = f"{owner}/{name}"
            return owner, name, num

        # If it's a numeric ID, we need to know the repository
        if pr_input.isdigit():
            if not self.repo:
                # Try to auto-detect from local git repo
                try:
                    repo_info_json = self.run_gh(["repo", "view", "--json", "name,owner"])
                    repo_info = json.loads(repo_info_json)
                    owner = repo_info["owner"]["login"]
                    name = repo_info["name"]
                    self.repo = f"{owner}/{name}"
                except Exception:
                    raise ValueError(
                        "Could not auto-detect local GitHub repository. "
                        "Please provide a full PR URL, or specify the repository via the --repo option."
                    )
            else:
                parts = self.repo.split("/")
                if len(parts) != 2:
                    raise ValueError("Repository must be in 'owner/repo' format.")
                owner, name = parts

            return owner, name, pr_input

        raise ValueError(f"Invalid PR input: '{pr_input}'. Must be a PR number or a GitHub PR URL.")

    def get_pr_details(self, pr_input: str) -> Dict:
        """
        Get PR title, body (description), list of changed files, and base commit SHA.
        """
        owner, name, pr_num = self.resolve_repo(pr_input)
        args = ["pr", "view", pr_num, "--json", "title,body,files,baseRefOid"]
        if self.repo:
            args.extend(["--repo", self.repo])

        output = self.run_gh(args)
        return json.loads(output)

    def get_pr_diff(self, pr_input: str) -> str:
        """
        Get the diff of the entire PR (base → HEAD).
        """
        owner, name, pr_num = self.resolve_repo(pr_input)
        args = ["pr", "diff", pr_num]
        if self.repo:
            args.extend(["--repo", self.repo])

        return self.run_gh(args)

    def get_diff_up_to_commit(self, pr_input: str, base_sha: str, target_sha: str) -> str:
        """
        Get the cumulative diff from the PR base commit up to and including the target commit.
        Uses the GitHub compare API so only commits at or before target_sha are included.
        """
        owner, name, _ = self.resolve_repo(pr_input)
        args = [
            "api",
            f"repos/{owner}/{name}/compare/{base_sha}...{target_sha}",
            "-H", "Accept: application/vnd.github.diff",
        ]
        return self.run_gh(args)

    def get_commit_details(self, pr_input: str, commit_sha: str) -> Tuple[Dict, str]:
        """
        Get commit metadata and commit diff.
        Returns (commit_json, commit_diff)
        """
        owner, name, _ = self.resolve_repo(pr_input)
        
        # Get commit metadata (message, files list)
        metadata_args = ["api", f"repos/{owner}/{name}/commits/{commit_sha}"]
        metadata_json = self.run_gh(metadata_args)
        commit_data = json.loads(metadata_json)
        
        # Get commit diff
        diff_args = ["api", f"repos/{owner}/{name}/commits/{commit_sha}", "-H", "Accept: application/vnd.github.diff"]
        commit_diff = self.run_gh(diff_args)
        
        return commit_data, commit_diff
