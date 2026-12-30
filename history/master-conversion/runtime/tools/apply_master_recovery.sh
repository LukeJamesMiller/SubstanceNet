#!/usr/bin/env bash
# Owner shell only. Check a staged candidate using the retained private imports.
set -euo pipefail
umask 077
die() { printf '%s\n' "$*" >&2; exit 1; }
base=4f4d9ff193a1d544efef26f915e908c2f48aa77d
rev=${1:-}
mode=${2:-check}
[[ $# -le 2 && $rev =~ ^[a-f0-9]{40}$ && $mode =~ ^(check|apply|rollback)$ ]] ||
  die 'Usage: bash apply_master_recovery.sh FULL_COMMIT [check|apply|rollback]'
cd "$HOME"
repo=$HOME/SubstanceNet
export GIT_NO_REPLACE_OBJECTS=1
[[ $(git -C "$repo" show -s --format=%P "$rev") == "$base" ]] || die 'Unexpected parent'
agent=SubstanceNet_Next_Review_04
runtime=substancenet-runtime
files=("$agent/next_agent/"{agent,models,owner,problem_policy,problems,production,supervisor}.py
       "$runtime/substancenet_census_controls.py" SubstanceNet/substancenet_master_sources.py)
state=.substancenet-runtime/e9ec1268e482f85d
master=$state/parquet-master
controller=$master/517bfebe48b5ebafe1c6/next-agent
for path in "$state/supervisor.lock" "$controller/controller.lock" "$master/stop.json" "${files[@]}"; do
  [[ -f $path && $(realpath "$path") == "$HOME/$path" ]] || die "Missing or linked: $path"
done
exec 8<"$state/supervisor.lock" 9<"$controller/controller.lock"
flock -n 8 && flock -n 9 || die 'Controller busy'
[[ -f $master/stop.json ]] || die 'Owner stop required'
from=$base
to=$rev
if [[ $mode == rollback ]]; then from=$rev; to=$base; fi
check_files() {
  local reference=$1 prefix=$2 file
  for file in "${files[@]}"; do
    git -C "$repo" cat-file blob "$reference:runtime/$file" | cmp -s - "$prefix/$file" ||
      die "Different source, refusing to overwrite: $file"
  done
}
check_files "$from" "$HOME"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
git -C "$repo" diff --no-ext-diff --no-textconv --no-renames --src-prefix=a/ --dst-prefix=b/ \
  "$from" "$to" -- "${files[@]/#/runtime/}" > "$stage/change.diff"
[[ $(grep -c '^diff --git ' "$stage/change.diff") == "${#files[@]}" ]] || die 'Unexpected module count'
git apply --check -p2 "$stage/change.diff"
mkdir -p "$stage/$agent/tests"
cp -p --parents "$agent/AGENTS.md" "$agent"/next_agent/*.py "${files[@]:7}" "$stage/"
git -C "$stage" apply -p2 "$stage/change.diff"
check_files "$to" "$stage"
if [[ $mode != rollback ]]; then
  git -C "$repo" archive "$rev:runtime/$agent/tests" | tar -x -C "$stage/$agent/tests"
  (
    cd "$stage"
    export PYTHONDONTWRITEBYTECODE=1
    export PYTHONPATH="$stage/$agent:$stage/$agent/tests:$stage/$runtime:$stage/SubstanceNet:$repo:$repo/checks:$HOME/$runtime"
    echo 'Testing temporary controller copies with synthetic owner controls, jobs and provider replies.'
    "$HOME/$runtime/.venv/bin/python" -B -m unittest test_family_progress test_owner_release \
      test_send_guard test_census_visibility test_owner_receipts test_answer_bookkeeping \
      test_recovery test_accounting_recovery test_harness test_review04 test_master_coverage test_master_reporting \
      > "$stage/fixtures.log" 2>&1 || { cat "$stage/fixtures.log" >&2; exit 1; }
    grep '^Ran [0-9]' "$stage/fixtures.log"
    parquet="$HOME/substancenet-parquet/bin/python"
    echo 'Testing native reads and document traces on temporary Parquet fixtures.'
    "$parquet" -B -c 'import pyarrow.parquet'
    "$parquet" -B -m unittest test_master_product_access
  )
fi
check_files "$from" "$HOME"
if [[ $mode == check ]]; then
  echo 'Staged checks passed. Installed files unchanged. Owner stop retained.'
  exit 0
fi
backup=$(mktemp -d "$HOME/master-code-backup.XXXXXXXX")
printf 'Private backup: %s\n' "$backup"
cp -p --parents "${files[@]}" "$backup/"
check_files "$from" "$backup"
printf '%s\n' "$from" > "$backup/revision"
check_files "$from" "$HOME"
[[ -f $master/stop.json ]] || die 'Owner stop required'
git apply -p2 "$stage/change.diff"
for path in "${files[@]}"; do
  chmod --reference="$backup/$path" "$path"
done
check_files "$to" "$HOME"
printf 'Verified %s of %s modules. Owner stop retained. No restart requested.\n' "$mode" "${#files[@]}"
