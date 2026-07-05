import os
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional

from google import genai
from google.genai import errors as genai_errors


class BaseAnalyzer(ABC):
    @abstractmethod
    def analyze(self, prompt: str) -> str:
        """Calls the LLM with the given prompt and returns the response text."""
        pass

    @staticmethod
    def build_prompt(
        pr_meta: Dict,
        pr_diff: str,
        commit_meta: Optional[Dict] = None,
        commit_diff: Optional[str] = None,
    ) -> str:
        prompts_dir = Path(__file__).parent / "prompts"
        intro = (prompts_dir / "intro.md").read_text()
        instructions = (prompts_dir / "instructions.md").read_text()

        title = pr_meta.get("title", "Untitled PR")
        body = pr_meta.get("body", "No description provided.")
        files = [f.get("path") for f in pr_meta.get("files", [])]

        prompt_parts = [
            intro,
            "\n=== PULL REQUEST DETAILS ===",
            f"Title: {title}",
            f"Description:\n{body}",
            "Files Changed:\n" + "\n".join(f"- {path}" for path in files),
        ]

        if commit_meta and commit_diff:
            commit_msg = commit_meta.get("commit", {}).get(
                "message", "No commit message."
            )
            sha = commit_meta.get("sha", "")
            prompt_parts.extend(
                [
                    "\n=== TARGET COMMIT DETAIL ===",
                    f"Commit SHA: {sha}",
                    f"Commit Message: {commit_msg}",
                    f"Commit Diff:\n```diff\n{commit_diff}\n```",
                ]
            )
        # prompt_parts.extend(
        #     [
        #         "\n⚠️  HARD CONSTRAINT — COMMIT SCOPE ⚠️\n"
        #         'The "=== FULL PULL REQUEST DIFF ===" is the cumulative diff from the PR base '
        #         "branch up to and INCLUDING the TARGET COMMIT. It represents the full state of "
        #         "what has been built so far — treat every change in it as already completed work "
        #         "and use it freely as context. "
        #         "Your PRIMARY FOCUS for analysis is the TARGET COMMIT listed under "
        #         '"=== TARGET COMMIT DETAIL ===". Use the full PR diff to understand what existed '
        #         "before this commit so you can explain WHY the developer made the changes they did "
        #         "in the target commit. "
        #         "Do NOT speculate about or reference any changes beyond the target commit — "
        #         "those are future/unknown work."
        #     ]
        # )

        prompt_parts.extend(
            [
                "\n=== FULL PULL REQUEST DIFF ===",
                f"```diff\n{pr_diff}\n```",
                "\n=== INSTRUCTIONS FOR YOUR ANALYSIS ===",
                instructions,
            ]
        )

        return "\n".join(prompt_parts)


class GeminiAnalyzer(BaseAnalyzer):
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        self.model_name = model_name
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Gemini API key is not set. Please set the GEMINI_API_KEY or GOOGLE_API_KEY environment variable."
            )
        self.client = genai.Client(api_key=api_key)

    def analyze(self, prompt: str) -> str:
        for attempt in range(3):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name, contents=prompt
                )
                return response.text
            except genai_errors.ClientError as e:
                if e.code != 429 or attempt == 2:
                    raise
                print(f"Rate limit hit. Retrying in 60s (attempt {attempt + 1}/3)...")
                time.sleep(60)


class OpenAIAnalyzer(BaseAnalyzer):
    def __init__(self, model_name: str = "gpt-4o"):
        self.model_name = model_name
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OpenAI API key is not set. Please set the OPENAI_API_KEY environment variable."
            )
        try:
            import openai

            self.client = openai.OpenAI(api_key=api_key)
        except ImportError:
            raise ImportError(
                "The 'openai' package is required. Please install it using: pip install openai"
            )

    def analyze(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": "You are a principal software engineer and expert code reviewer.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        return response.choices[0].message.content


class AnthropicAnalyzer(BaseAnalyzer):
    def __init__(self, model_name: str = "claude-3-5-sonnet-latest"):
        self.model_name = model_name
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "Anthropic API key is not set. Please set the ANTHROPIC_API_KEY environment variable."
            )
        try:
            import anthropic

            self.client = anthropic.Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError(
                "The 'anthropic' package is required. Please install it using: pip install anthropic"
            )

    def analyze(self, prompt: str) -> str:
        response = self.client.messages.create(
            model=self.model_name,
            max_tokens=4000,
            system="You are a principal software engineer and expert code reviewer.",
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text


def get_analyzer(provider: str, model_name: Optional[str] = None) -> BaseAnalyzer:
    provider = provider.lower()
    if provider == "gemini":
        return GeminiAnalyzer(model_name or "gemini-2.5-flash")
    elif provider == "openai":
        return OpenAIAnalyzer(model_name or "gpt-4o")
    elif provider == "anthropic":
        return AnthropicAnalyzer(model_name or "claude-3-5-sonnet-20241022")
    else:
        raise ValueError(
            f"Unknown provider '{provider}'. Supported providers are: gemini, openai, anthropic"
        )
