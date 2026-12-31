#!/bin/bash
# bash tools/send.sh "message" post|reel|lookup|videos|speech     push, wait for GitHub, show what happened
cd "$(dirname "$0")/.."; R=manuelasa/autopost
case "$2" in lookup) W="Look up photos";; videos) W="Look up videos";; speech) W="Transcribe speech";; reel) W="Make and queue Reels"; D=reels;; post) W="Make and queue posts"; D=posts;; *) echo "say post, reel, lookup, videos or speech"; exit 1;; esac
if [ -n "$D" ]; then
  F=$( { git diff --name-only --diff-filter=AM HEAD -- "$D/*.json"; git ls-files -o --exclude-standard -- "$D/*.json"; } | sort -u)
  [ -z "$F" ] || python3 guide.py $F || { echo "NOT SENT: fix the points above"; exit 1; }
fi
git add -A; git commit -qm "$1"; for i in 1 2 3; do git pull -q --rebase origin main && git push -q origin HEAD:main && ok=1 && break; sleep 4; done; [ -z "$ok" ] && { echo "PUSH FAILED"; exit 1; }
sha=$(git rev-parse HEAD); id=
for i in $(seq 1 14); do sleep 5; id=$(gh api "repos/$R/actions/runs?head_sha=$sha" -q ".workflow_runs[]|select(.name==\"$W\")|.id" | head -1); [ -n "$id" ] && break; done
[ -z "$id" ] && { echo "NO RUN STARTED (did the file change?)"; exit 1; }
for i in $(seq 1 150); do st=$(gh api repos/$R/actions/runs/$id -q .status); [ "$st" = completed ] && break; sleep 8; done; sleep 5
echo "run $id: $(gh api repos/$R/actions/runs/$id -q .conclusion)"
gh run view $id -R $R --log 2>&1 | cut -f3- | sed -E 's/^[^ ]*Z //' | grep -E "sharp [0-9]|passed over|post [0-9]+:|^PHOTO|^REEL|^SPEECH|videos$|Error|rror:" | cut -c1-1700
git pull -q --rebase origin main; echo FINISHED
