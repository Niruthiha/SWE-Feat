#!/bin/bash
# Depth-1 fetch of SWE-bench Pro base commits (public GitHub) into ./clones (bare). Same as ../repos/fetch_repos.sh,
# restricted to swebench_pro and deepswe rows (DeepSWE: the local clones are partial, blobs missing). Delete ./clones afterwards.
X=/mnt/c/Users/$USER/SWE-Feat/analysis/xbench
O=$X/interfaces; C=$O/clones; mkdir -p $C
awk -F'\t' '$1!="featurebench"{print $2}' $X/repos/repo_commits.tsv | sort -u | while read repo; do
  d=$C/$(echo "$repo" | sed 's/[^A-Za-z0-9]/_/g')
  shas=$(awk -F'\t' -v r="$repo" '$1!="featurebench" && $2==r {print $3}' $X/repos/repo_commits.tsv | sort -u | tr '\n' ' ')
  if [ ! -d $d ]; then git init -q --bare $d; git -C $d remote add origin "https://github.com/${repo%.git}.git"; fi
  missing=""
  for s in $shas; do git -C $d cat-file -e "$s^{commit}" 2>/dev/null || missing="$missing $s"; done
  if [ -n "$missing" ]; then
    t0=$(date +%s)
    GIT_TERMINAL_PROMPT=0 timeout 1800 git -C $d fetch -q --depth 1 --no-tags --filter=blob:limit=1m origin $missing 2>&1 | tail -2
    echo "$repo fetched $(echo $missing | wc -w) commits in $(( $(date +%s) - t0 ))s"
  else echo "$repo ok"; fi
done
du -sh $C

