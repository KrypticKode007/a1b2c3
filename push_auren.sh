#!/data/data/com.termux/files/usr/bin/bash
set -e

cd ~/a1b2c3

echo "1. Checking Python syntax (excluding ./modules)..."
python3 -m compileall -q -x '/modules/' .

echo "2. Running pytest suite..."
pytest -v

if [[ -z $(git status -s) ]]; then
    echo "Working tree clean. Nothing new to push."
    exit 0
fi

BRANCH=$(git rev-parse --abbrev-ref HEAD)
MSG="${1:-"Update Auren unified formula & runtime ($(date +'%Y-%m-%d %H:%M'))"}"

echo "3. Owner approval is required before commit or push."
if [[ ! -t 0 || ! -r /dev/tty ]]; then
    echo "BLOCKED: Commit and push require an interactive owner terminal."
    exit 3
fi

git add -A
git diff --cached --quiet && {
    echo "No staged changes. Nothing to commit."
    exit 0
}

# The pre-commit hook prompts for the staged diff fingerprint.
git commit -m "$MSG"
git pull --rebase origin "$BRANCH" || true

# The pre-push hook prompts for the exact remote and commit hash.
git push -u origin "$BRANCH"
echo "Done! Pushed to GitHub."
