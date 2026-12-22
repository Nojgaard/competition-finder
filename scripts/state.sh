#!/usr/bin/env bash
# Keep data/competitions.json between runs on its own `state` branch.
#   state.sh restore   copy it from the branch; a missing branch is a first run
#   state.sh save      commit it to the branch if it changed
set -euo pipefail

branch=state
name=competitions.json
file=data/$name

cd "$(git rev-parse --show-toplevel)"

# Sets $parent to the branch's commit, or to nothing if there is no branch.
# Any other error stops the script: a network failure must not look like a
# first run, because that would discard the saved state.
fetch_parent() {
  parent=
  local status=0
  git ls-remote --exit-code --heads origin "refs/heads/$branch" >/dev/null || status=$?
  if [ "$status" -eq 0 ]; then
    git fetch --quiet --depth=1 origin "refs/heads/$branch"
    parent=$(git rev-parse FETCH_HEAD)
  elif [ "$status" -ne 2 ]; then
    echo "Could not read the $branch branch" >&2
    exit "$status"
  fi
}

case "${1:-}" in
  restore)
    fetch_parent
    if [ -z "$parent" ]; then
      echo "No $branch branch yet: first run, starting empty"
      exit 0
    fi
    mkdir -p "$(dirname "$file")"
    git show "$parent:$name" >"$file.tmp"
    mv "$file.tmp" "$file"
    echo "Restored $file from $parent"
    ;;
  save)
    fetch_parent
    blob=$(git hash-object -w "$file")
    tree=$(printf '100644 blob %s\t%s\n' "$blob" "$name" | git mktree)
    if [ -n "$parent" ] && [ "$tree" = "$(git rev-parse "$parent^{tree}")" ]; then
      echo "State unchanged"
      exit 0
    fi
    commit=$(git -c user.name="github-actions[bot]" \
      -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
      commit-tree "$tree" ${parent:+-p "$parent"} -m "Update competitions $(date +%F)")
    git push --quiet origin "$commit:refs/heads/$branch"
    echo "Saved $file as $commit"
    ;;
  *)
    echo "usage: $0 restore|save" >&2
    exit 64
    ;;
esac
