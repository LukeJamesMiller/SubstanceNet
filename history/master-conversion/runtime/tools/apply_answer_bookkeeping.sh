#!/usr/bin/env bash
# Owner shell only. Fetch the reviewed commit first. No restart or data changes.
set -euo pipefail
umask 077
die() { printf '%s\n' "$*" >&2; exit 1; }
base=8902fe6d4432cea4fa5902ed382ff4ddc32dcf36
rev=${1:-}
mode=${2:-check}
[[ $# -le 2 && $rev =~ ^[a-f0-9]{40}$ && $mode =~ ^(check|apply)$ ]] ||
  die 'Usage: bash apply_answer_bookkeeping.sh FULL_COMMIT [check|apply]'
cd "$HOME"
repo=$HOME/SubstanceNet
export GIT_NO_REPLACE_OBJECTS=1
[[ $(git -C "$repo" show -s --format=%P "$rev") == "$base" ]] || die 'Unexpected parent'
agent=SubstanceNet_Next_Review_04
runtime=substancenet-runtime
files=("$agent/next_agent/supervisor.py" "$runtime/substancenet_census_controls.py")
state=.substancenet-runtime/e9ec1268e482f85d
master=$state/parquet-master
controller=$master/517bfebe48b5ebafe1c6/next-agent
for path in "$state/supervisor.lock" "$controller/controller.lock" "$master/stop.json" "${files[@]}"; do
  [[ -f $path && $(realpath "$path") == "$HOME/$path" ]] || die "Missing or linked: $path"
done
exec 8<"$state/supervisor.lock" 9<"$controller/controller.lock"
flock -n 8 && flock -n 9 || die 'Controller busy'
[[ -f $master/stop.json ]] || die 'Owner stop required'
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
git -C "$repo" diff --no-ext-diff --no-textconv --no-renames --src-prefix=a/ --dst-prefix=b/ \
  "$base" "$rev" -- "${files[@]/#/runtime/}" > "$tmp/change.diff"
[[ $(grep -c '^diff --git ' "$tmp/change.diff") == 2 ]] || die 'Expected two module changes'
git apply --check -p2 "$tmp/change.diff"
sha256sum "${files[@]}" > "$tmp/before"
mkdir -p "$tmp/$agent/next_agent" "$tmp/$runtime"
cp "$agent"/next_agent/*.py "$tmp/$agent/next_agent/"
cp "${files[1]}" "$tmp/$runtime/"
git -C "$tmp" apply -p2 "$tmp/change.diff"
git -C "$repo" show "$rev:runtime/$agent/tests/test_answer_bookkeeping.py" > "$tmp/test_answer_bookkeeping.py"
(cd "$tmp" && PYTHONPATH="$tmp/$agent:$tmp/$runtime:$repo:$HOME/$runtime:$HOME/$agent/tests" \
  "$HOME/$runtime/.venv/bin/python" -B -m unittest test_answer_bookkeeping)
sha256sum --quiet -c "$tmp/before"
if [[ $mode == check ]]; then
  echo 'Candidate passed. Installed files unchanged.'
  exit 0
fi
backup=$(mktemp -d "$HOME/answer-backup.XXXXXXXX")
printf 'Private backup: %s\n' "$backup"
cp -p --parents "${files[@]}" "$backup/"
printf '%s\n' "$rev" > "$backup/revision"
[[ -f $master/stop.json ]] || die 'Owner stop required'
sha256sum --quiet -c "$tmp/before"
git apply -p2 "$tmp/change.diff"
for path in "${files[@]}"; do
  chmod --reference="$backup/$path" "$path"
  cmp "$tmp/$path" "$path"
done
echo 'Installed both tested changes. No restart requested.'
