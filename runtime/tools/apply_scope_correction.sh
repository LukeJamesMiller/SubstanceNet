#!/usr/bin/env bash
# Apply only the reviewed scope correction to the already stopped installation.
# Never launches the controller, changes settings or modifies data.
set -euo pipefail
umask 077
die() { printf '%s\n' "$*" >&2; exit 1; }
base=ddf30c17db42684f9f46dea4d0ab8a133d1e8b45
rev=${1:-}
mode=${2:-check}
[[ $# -le 2 && $rev =~ ^[a-f0-9]{40}$ && $mode =~ ^(check|apply)$ ]] ||
  die 'Usage: bash apply_scope_correction.sh REVIEWED_COMMIT [check|apply]'
cd "$HOME"
repo="$HOME/SubstanceNet"
export GIT_NO_REPLACE_OBJECTS=1
[[ $(git -C "$repo" show -s --format=%P "$rev") == "$base" ]] ||
  die 'Reviewed correction must be the direct child of the audited baseline'
agent=SubstanceNet_Next_Review_04
state=.substancenet-runtime/e9ec1268e482f85d
master=$state/parquet-master
controller=$master/517bfebe48b5ebafe1c6/next-agent
files=("$agent/AGENTS.md" "$agent/next_agent/supervisor.py" "$agent/next_agent/agent.py" "SubstanceNet/substancenet_master_sources.py")
for path in "$state/supervisor.lock" "$controller/controller.lock" "$master/stop.json" "${files[@]}"; do
  [[ -f $path && $(realpath "$path") == "$HOME/$path" ]] || die "Missing or linked: $path"
done
exec 8<"$state/supervisor.lock" 9<"$controller/controller.lock"
flock -n 8 && flock -n 9 || die 'Controller busy'
[[ -f $master/stop.json ]] || die 'Owner stop required'
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
sha256sum "${files[@]}" > "$tmp/before"
pending=()
for path in "${files[@]}"; do
  patch_file="$tmp/${path//\//_}.diff"
  git -C "$repo" diff --no-ext-diff --no-textconv --no-renames --src-prefix=a/ --dst-prefix=b/ \
    "$base" "$rev" -- "runtime/$path" > "$patch_file"
  [[ -s "$patch_file" && $(grep -c '^diff --git ' "$patch_file") == 1 ]] || die "Missing scope diff for $path"
  if git apply --reverse --check -p2 "$patch_file" >/dev/null 2>&1; then
    printf 'Already applied: %s\n' "$path"
  elif git apply --check -p2 "$patch_file"; then
    pending+=("$patch_file")
  elif [[ $path == "SubstanceNet/substancenet_master_sources.py" ]]; then
    # A repository checkout may already contain the separately corrected root
    # module instead of the later installed runtime snapshot.
    if cmp -s "$path" <(git -C "$repo" show "$rev:substancenet_master_sources.py"); then
      printf 'Corrected repository module already present: %s\n' "$path"
    else
      die "Overlapping local change in $path; preserve it and reconcile the diff"
    fi
  else
    die "Overlapping local change in $path; preserve it and reconcile the diff"
  fi
done
if (( ${#pending[@]} )); then
  git apply --check -p2 "${pending[@]}"
fi
sha256sum --quiet -c "$tmp/before"
if [[ $mode == check ]]; then
  printf 'Scope correction checked: %s pending source differences. Installation unchanged.\n' "${#pending[@]}"
  exit 0
fi
if (( ! ${#pending[@]} )); then
  echo 'Scope correction already present. Controller remains stopped.'
  exit 0
fi
backup=$(mktemp -d "$HOME/scope-correction-backup.XXXXXXXX")
cp -p --parents "${files[@]}" "$backup/"
printf '%s\n' "$rev" > "$backup/revision"
[[ -f $master/stop.json ]] || die 'Owner stop required'
sha256sum --quiet -c "$tmp/before"
git apply -p2 "${pending[@]}"
for patch_file in "${pending[@]}"; do
  git apply --reverse --check -p2 "$patch_file"
done
echo "Applied only the scope correction. Backup: $backup. Controller remains stopped."
