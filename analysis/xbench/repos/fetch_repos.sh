#!/bin/bash
# Shallow (depth 1) fetch of each needed base commit from public GitHub into bare repos inside the output folder.
# Blobs larger than 1 MB are filtered out (never source files we need). Nothing is sent anywhere except git protocol requests.
O=$SCRATCH/ana_repos
C=$O/clones; mkdir -p $C
git --version
cut -f2 $O/repo_commits.tsv | tail -n +2 | sort -u | while read repo; do
  d=$C/$(echo "$repo" | sed 's/[^A-Za-z0-9]/_/g')
  shas=$(awk -F'\t' -v r="$repo" 'NR>1 && $2==r {print $3}' $O/repo_commits.tsv | sort -u | tr '\n' ' ')
  if [ ! -d $d ]; then git init -q --bare $d; git -C $d remote add origin "https://github.com/${repo%.git}.git"; fi
  missing=""
  for s in $shas; do git -C $d cat-file -e "$s^{commit}" 2>/dev/null || missing="$missing $s"; done
  if [ -n "$missing" ]; then
    t0=$(date +%s)
    GIT_TERMINAL_PROMPT=0 timeout 1800 git -C $d fetch -q --depth 1 --no-tags --filter=blob:limit=1m origin $missing 2>&1 | tail -2
    echo "$repo fetched $(echo $missing | wc -w) commits in $(( $(date +%s) - t0 ))s size $(du -sh $d | cut -f1)"
  else echo "$repo ok"; fi
done
du -sh $C
