"""
Deploy Delay Sense UI (this folder) to a Hugging Face Docker Space.

Usage:
  pip install huggingface_hub
  huggingface-cli login   # one time
  python deploy_to_hf.py --repo <username>/delay-sense
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--repo",
        required=True,
        help="Target Space repo, e.g. 'yourname/delay-sense'",
    )
    parser.add_argument(
        "--private",
        action="store_true",
        help="Create the Space as private",
    )
    args = parser.parse_args()

    try:
        from huggingface_hub import HfApi, create_repo
    except ImportError:
        print("[!] huggingface_hub not installed. Run: pip install huggingface_hub")
        return 1

    folder = Path(__file__).resolve().parent
    print(f"[i] Deploying {folder} -> https://huggingface.co/spaces/{args.repo}")

    api = HfApi()
    create_repo(
        repo_id=args.repo,
        repo_type="space",
        space_sdk="docker",
        private=args.private,
        exist_ok=True,
    )

    ignore = [
        "node_modules/*",
        ".next/*",
        "out/*",
        ".git/*",
        ".env*",
        "*.log",
    ]

    api.upload_folder(
        folder_path=str(folder),
        repo_id=args.repo,
        repo_type="space",
        ignore_patterns=ignore,
        commit_message="Deploy Delay Sense UI",
    )

    print(f"[\u2713] Done. Visit https://huggingface.co/spaces/{args.repo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
