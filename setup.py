from setuptools import setup, find_packages

setup(
    name="conrad-analyzer",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "click>=8.0.0",
        "google-genai>=1.0.0",
        "rich>=12.0.0",
    ],
    entry_points={
        "console_scripts": [
            "conrad-analyze=conrad.cli:main",
            "conrad-backward-reason=conrad.backward_reasoning_cli:main",
        ],
    },
)
