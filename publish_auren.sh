#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

if [ -n "$1" ]; then
  sed -i "s|https://lemonsqueezy.com|$1|g" README.md PRICING.md
  echo "Updated storefront URL to: $1"
fi

python3 -m compileall -q -x '/modules/|/\.git/' .
python3 -m pytest -q

mkdir -p dist
if [[ ! -t 0 || ! -r /dev/tty ]]; then
  echo "BLOCKED: Commit and push require an interactive owner terminal." >&2
  exit 3
fi

git add -A
MSG="${2:-chore(v5.4.0): update storefront, license manager, and release bundle}"
git diff --cached --quiet || git commit -m "$MSG"

git archive --format=zip --prefix=Auren-Workstation-v5.4.0/ HEAD -o dist/Auren-Workstation-v5.4.0.zip
# Do not rebase or rewrite owner history automatically.
git push origin main --tags

echo "SUCCESS: Built dist/Auren-Workstation-v5.4.0.zip and pushed to GitHub main."
