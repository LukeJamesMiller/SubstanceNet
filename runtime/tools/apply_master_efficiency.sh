#!/usr/bin/env bash
# Owner shell only. Stage against the installed sources, including local repairs.
set -euo pipefail
umask 077
die() { printf '%s\n' "$*" >&2; exit 1; }
base=a0e483c902cdbdda7ea3202ab4e272276bb0e1c9
rev=${1:-}
mode=${2:-check}
restore=${3:-}
[[ $rev =~ ^[0-9a-f]{40}$ && ( ( $mode =~ ^(check|apply)$ && $# -le 2 ) ||
    ( $mode == rollback && $# == 3 ) ) ]] ||
    die 'Usage: bash apply_master_efficiency.sh FULL_COMMIT [check|apply|rollback BACKUP_PATH]'
cd "$HOME"
repo="$HOME/SubstanceNet"
agent=SubstanceNet_Next_Review_04
runtime=substancenet-runtime
export GIT_NO_REPLACE_OBJECTS=1
git -C "$repo" merge-base --is-ancestor "$base" "$rev" || die 'Unexpected source baseline'
[[ $(git -C "$repo" rev-parse "$rev^:runtime") == "$(git -C "$repo" rev-parse "$base:runtime")" ]] ||
    die 'Supply the exact reviewed change commit, not a later report'
git -C "$repo" cat-file -e "$rev:runtime/tools/apply_master_efficiency.sh"
files=()
for file in "$agent/next_agent/"{problems,problem_policy,supervisor,owner,storage}.py \
        SubstanceNet/substancenet_master_{batch,catalog,dispatch,sources,data}.py; do
    old=$(git -C "$repo" rev-parse "$base:runtime/$file")
    new=$(git -C "$repo" rev-parse "$rev:runtime/$file")
    if [[ $old != "$new" ]]; then files+=("$file"); fi
done
(( ${#files[@]} )) || die 'No reviewed changes'
state=.substancenet-runtime/e9ec1268e482f85d
master=$state/parquet-master
controller=$master/517bfebe48b5ebafe1c6/next-agent
require_stopped() {
    local path
    for path in "$state/supervisor.lock" "$controller/controller.lock" "$master/stop.json" "${files[@]}"; do
        [[ -f $path && $(realpath "$path") == "$HOME/$path" ]] || die "Missing or linked: $path"
    done
}
require_stopped
exec 8<"$state/supervisor.lock" 9<"$controller/controller.lock"
flock -n 8 && flock -n 9 || die 'Controller busy. Wait for the owner stop to finish.'
require_stopped

stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/original" "$stage/candidate/$agent/tests"
candidate=$stage/candidate
hashes() { (cd "$1" && sha256sum "${files[@]}"); }
verify() { hashes "$1" | cmp -s - "$2" || die "Source changed under $1. Preserve local edits and reconcile."; }
cp -p --parents "${files[@]}" "$stage/original/"
hashes "$stage/original" > "$stage/before"
if [[ $mode == rollback ]]; then
    [[ $restore == "$HOME/master-code-backup."* && -d $restore && $(realpath "$restore") == "$restore" &&
        $(cat "$restore/revision") == "$rev" ]] || die 'Supply the private backup from this installation'
    verify "$HOME" "$restore/after"
    verify "$restore" "$restore/before"
    (cd "$restore" && cp -p --parents "${files[@]}" "$candidate/")
    verify "$candidate" "$restore/before"
else
    # Test fixture imports can prepend their parent to sys.path. Keep them
    # beside the candidate native modules, out of the working checkout.
    cp -p --parents "$agent/AGENTS.md" "$agent"/next_agent/*.py SubstanceNet/substancenet_master*.py \
        SubstanceNet/substancenet_census_closeout.py SubstanceNet/checks/test_master_{catalog,coverage,reporting,acs_sequence}.py "$candidate/"
    git -C "$repo" archive "$rev:runtime/$agent/tests" | tar -x -C "$candidate/$agent/tests"
    for file in "${files[@]}"; do
        git -C "$repo" cat-file blob "$base:runtime/$file" > "$stage/base"
        git -C "$repo" cat-file blob "$rev:runtime/$file" > "$stage/new"
        if cmp -s "$stage/original/$file" "$stage/base"; then
            cat "$stage/new" > "$candidate/$file"
        else
            git merge-file -p "$stage/original/$file" "$stage/base" "$stage/new" > "$candidate/$file" ||
                die "Overlapping changes in $file. Installed files unchanged."
            echo "Retained local changes in $file"
        fi
    done
    hashes "$candidate" > "$stage/tested"
    (
        cd "$candidate"
        controller_python="$HOME/$runtime/.venv/bin/python"
        parquet_python="$HOME/substancenet-parquet/bin/python"
        mkdir "$stage/fixture-home"
        # Never pass live cache overrides, control paths or provider credentials to fixtures.
        fixture_python() {
            env -i PATH="/usr/bin:/bin" HOME="$stage/fixture-home" TMPDIR="$stage/fixture-home" \
                GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file PYTHONDONTWRITEBYTECODE=1 \
                PYTHONPATH="$candidate/$agent:$candidate/$agent/tests:$candidate/SubstanceNet:$candidate/SubstanceNet/checks:$HOME/$runtime" \
                "$@"
        }
        echo 'Testing stopped controller copies and simulated owner controls.'
        fixture_python "$controller_python" -B -m unittest test_family_selection test_family_progress test_owner_release \
            test_send_guard test_census_visibility test_owner_receipts test_answer_bookkeeping test_recovery \
            test_accounting_recovery test_harness test_review04 test_master_coverage test_master_reporting \
            > "$stage/fixtures.log" 2>&1 || { cat "$stage/fixtures.log" >&2; exit 1; }
        grep '^Ran [0-9]' "$stage/fixtures.log"
        echo 'Testing temporary storage, dispatch, provenance and Parquet fixtures.'
        fixture_python "$parquet_python" -B -c 'import pyarrow.parquet'
        fixture_python "$parquet_python" -B -m unittest test_split_streaming test_receipt_scope test_map_reuse \
            test_storage_release test_master_catalog test_master_product_access test_master_acs_sequence
    )
    verify "$candidate" "$stage/tested"
fi
hashes "$candidate" > "$stage/after"
verify "$HOME" "$stage/before"
if cmp -s "$stage/before" "$stage/after"; then
    echo 'Already matches. No installed files changed.'
    exit 0
fi
(
    cd "$stage"
    for file in "${files[@]}"; do
        git diff --no-index --no-ext-diff --no-textconv --no-renames --src-prefix=a/ --dst-prefix=b/ \
            "original/$file" "candidate/$file" || [[ $? == 1 ]]
    done
) > "$stage/change.diff"
git apply --whitespace=nowarn --check -p2 "$stage/change.diff"
if [[ $mode == check ]]; then
    echo 'Staged checks passed. Installed files unchanged. Owner stop retained.'
    exit 0
fi
backup=$(mktemp -d "$HOME/master-code-backup.XXXXXXXX")
printf 'Private backup: %s\n' "$backup"
cp -p --parents "${files[@]}" "$backup/"
cp "$stage/before" "$stage/after" "$backup/"
printf '%s\n' "$rev" > "$backup/revision"
verify "$backup" "$backup/before"
verify "$HOME" "$backup/before"
require_stopped
git apply --whitespace=nowarn -p2 "$stage/change.diff"
for file in "${files[@]}"; do chmod --reference="$backup/$file" "$file"; done
verify "$HOME" "$backup/after"
printf 'Verified %s. Owner stop retained. No restart, cleanup or budget change.\n' "$mode"
