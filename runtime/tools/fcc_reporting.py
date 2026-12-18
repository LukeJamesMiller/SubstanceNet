"""Integrate published runtime changes once under the stopped controller locks."""
import subprocess

from reconcile_reporting import reconcile


def sync(home):
    """Preserve unstaged review edits and allow local conversion if reporting is unavailable."""
    try:
        reconcile(home, retain_conflicting_mirrors=True)
    except (OSError, subprocess.SubprocessError, ValueError, SyntaxError) as error:
        # Git and hooks can emit credential-bearing URLs. Only expose fixed
        # checks from reconcile, never arbitrary output, source or arguments.
        detail = type(error).__name__
        if type(error) is ValueError and str(error).startswith((
                'Git ', 'Expected ', 'Kept the staged', 'Additional upstream changes.',
                'Additional local working', 'Overlapping owner instructions.',
                'The checkout changed', 'Pending Git operation:', 'Use the ordinary')):
            detail = str(error).splitlines()[0][:160]
        print(f'GitHub reporting still pending | {detail}', flush=True)
        return False
    print('GitHub history integrated locally | publication follows the normal reporting cycle', flush=True)
    return True
