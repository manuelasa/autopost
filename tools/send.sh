#!/bin/bash
# bash tools/send.sh "message" post|lookup   push, wait for GitHub, show what happened
cd "$(dirname "$0")/.."; R=manuelasa/autopost
[ "$2" = lookup ] && W="Look up photos" || W="Make and queue posts"
if [ "$2" = post ]; then
  F=$( { git diff --name-only --diff-filter=AM HEAD -- 'posts/*.json'; git ls-files -o --exclude-standard -- 'posts/*.json'; } | sort -u)
  [ -z "$F" ] || python3 guide.py $F || { echo "NOT SENT: fix the points above"; exit 1; }
fi
git add -A; git commit -qm "$1"; git pull -q --rebase origin main; git push -q origin HEAD:main || { echo "PUSH FAILED"; exit 1; }
sha=$(git rev-parse HEAD); id=
for i in $(seq 1 12); do sleep 5; id=$(gh api "repos/$R/actions/runs?head_sha=$sha" -q ".workflow_runs[]|select(.name==\"$W\")|.id" | head -1); [ -n "$id" ] && break; done
[ -z "$id" ] && { echo "NO RUN STARTED"; exit 1; }
for i in $(seq 1 80); do st=$(gh api repos/$R/actions/runs/$id -q .status); [ "$st" = completed ] && break; sleep 8; done
echo "run $id: $(gh api repos/$R/actions/runs/$id -q .conclusion)"
gh run view $id -R $R --log 2>&1 | grep -E "sharp [0-9]|passed over|post [0-9]+:|PHOTO|rror" | sed 's/.*Z //' | cut -c1-200
git pull -q --rebase origin main; echo FINISHED
