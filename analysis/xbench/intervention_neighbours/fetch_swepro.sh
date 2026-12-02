#!/bin/bash
# Shallow (depth 1) fetch of the SWE-bench Pro base commits from public GitHub into bare repos for dryrun_swepro.py.
# Blobs > 1 MB filtered. Only git protocol requests; nothing else is sent. Delete $C afterwards if space is needed.
X=$(cd "$(dirname "$0")/.." && pwd); C=$HOME/features/xb_analysis/nb_clones; mkdir -p $C
awk -F'\t' '$1=="swebench_pro"{print $2}' $X/repos/repo_commits.tsv | sort -u | while read repo; do
  d=$C/$(echo "$repo" | sed 's/[^A-Za-z0-9]/_/g')
  shas=$(awk -F'\t' -v r="$repo" '$1=="swebench_pro" && $2==r {print $3}' $X/repos/repo_commits.tsv | sort -u | tr '\n' ' ')
  [ -d $d ] || { git init -q --bare $d; git -C $d remote add origin "https://github.com/${repo%.git}.git"; }
  missing=""; for s in $shas; do git -C $d cat-file -e "$s^{commit}" 2>/dev/null || missing="$missing $s"; done
  if [ -n "$missing" ]; then t0=$(date +%s)
    GIT_TERMINAL_PROMPT=0 timeout 1800 git -C $d fetch -q --depth 1 --no-tags --filter=blob:limit=1m origin $missing 2>&1 | tail -2
    echo "$repo fetched $(echo $missing | wc -w) commits in $(( $(date +%s) - t0 ))s"
  else echo "$repo ok"; fi
done
du -sh $C
