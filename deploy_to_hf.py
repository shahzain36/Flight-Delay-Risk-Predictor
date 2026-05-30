"""
Deploy the Flight Delay Risk Predictor to Hugging Face Spaces.
Usage:  python deploy_to_hf.py --token YOUR_HF_WRITE_TOKEN
"""
import argparse
import os

from huggingface_hub import HfApi, create_repo, upload_folder


REPO_ID = "shahzainmiza11/flight-delay-risk-predictor"
REPO_TYPE = "space"


def main():
    parser = argparse.ArgumentParser(description="Deploy to Hugging Face Spaces")
    parser.add_argument("--token", type=str, required=True, help="HF write-access token")
    args = parser.parse_args()

    api = HfApi(token=args.token)

    # Create the Space as a Docker space (Streamlit runs inside Docker)
    print(f"Creating/verifying Space: {REPO_ID} ...")
    create_repo(
        repo_id=REPO_ID,
        repo_type=REPO_TYPE,
        space_sdk="docker",
        exist_ok=True,
        token=args.token,
    )

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Files to upload
    files = [
        "app.py",
        "requirements.txt",
        "README.md",
        "model_training.py",
        "Dockerfile",
        ".streamlit/config.toml",
        "artifacts_auc3/best_model.joblib",
        "artifacts_auc3/preprocess.joblib",
        "artifacts_auc3/feature_metadata.joblib",
        "artifacts_auc3/model_comparison.csv",
        "artifacts_auc3/training_summary.json",
    ]

    for rel_path in files:
        local_path = os.path.join(base_dir, rel_path)
        if not os.path.exists(local_path):
            print(f"  [SKIP] {rel_path} — not found")
            continue
        print(f"  [UPLOAD] {rel_path} ...")
        api.upload_file(
            path_or_fileobj=local_path,
            path_in_repo=rel_path,
            repo_id=REPO_ID,
            repo_type=REPO_TYPE,
        )

    print(f"\n✅ Done! Your Space is live at:")
    print(f"   https://huggingface.co/spaces/{REPO_ID}")


if __name__ == "__main__":
    main()
