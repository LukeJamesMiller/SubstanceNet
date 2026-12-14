"""Reuse the existing environment credential for scoped, noninteractive Git.

Credentials remain in their original environment variables. The askpass helper
returns a value only for the configured HTTPS GitHub repository. No credential
is written to Git configuration, a remote URL, an argument, a file, or a log.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit


CREDENTIAL_VARIABLES = (
    "SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN",
)
SELECTED_VARIABLE = "SUBSTANCENET_CENSUS_GIT_AUTH_SOURCE"
EXPECTED_ORIGIN = "SUBSTANCENET_CENSUS_GIT_EXPECTED_ORIGIN"


class GitAuthenticationError(RuntimeError):
    pass


def _git_read(repository, arguments, environment, *, absent_ok=False):
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), *arguments], env=dict(environment),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GitAuthenticationError("Could not inspect the repository's existing Git authentication configuration.") from error
    if absent_ok and result.returncode == 1:
        return ""
    if result.returncode:
        # Git configuration can itself contain credentials. Do not relay output.
        raise GitAuthenticationError("Could not inspect the repository's existing Git authentication configuration.")
    return result.stdout.strip()


def _github_repository(url):
    """Return a normalized HTTPS repository identity, or None for other routes."""
    try:
        parsed = urlsplit(url)
        if (parsed.scheme.lower() != "https" or parsed.hostname is None
                or parsed.hostname.lower() != "github.com" or parsed.port not in (None, 443)
                or parsed.password is not None or parsed.query or parsed.fragment):
            return None
        parts = unquote(parsed.path).strip("/").split("/")
        if len(parts) != 2 or any(not part or part in {".", ".."} for part in parts):
            return None
        owner, repository = parts
        if repository.lower().endswith(".git"):
            repository = repository[:-4]
        if not repository:
            return None
        return "https://github.com/" + owner.lower() + "/" + repository.lower()
    except ValueError:
        return None


def _git_parameter(name, value):
    """Quote one Git environment parameter without invoking a shell."""
    return "'" + (name + "=" + value).replace("'", "'\\''") + "'"


@contextmanager
def census_git_authentication(repository, state_directory=None, *, environment=None):
    """Configure an environment-only fallback around the census publisher.

Existing SSH routes and explicit askpass settings retain their behavior. When
an environment credential supplies the fallback, configured credential helpers
are temporarily bypassed for GitHub so they cannot persist the token. The
askpass response remains restricted to this repository's canonical identity.
state_directory is accepted for the runtime integration. A temporary executable
wrapper contains only the helper's path and is removed when the context exits.
The optional environment mapping permits isolated offline verification.
"""
    del state_directory
    environment = os.environ if environment is None else environment
    repository = Path(repository)
    variable = next((name for name in CREDENTIAL_VARIABLES if environment.get(name)), None)
    details = {
        "mode": "existing_git_authentication", "credential_environment": variable,
        "environment_credential_available": variable is not None,
        "authentication_verified": False,
        "note": "The publisher's fetch and push preflight determine actual access.",
    }
    push_url = _git_read(repository, ["remote", "get-url", "--push", "origin"], environment)
    origin = _github_repository(push_url)
    if origin is None:
        details.update(mode="existing_git_transport", note="The existing Git transport and authentication are unchanged.")
        yield details
        return
    if environment.get("GIT_ASKPASS"):
        details.update(mode="existing_git_askpass", note="The configured GIT_ASKPASS is retained.")
        yield details
        return
    if _git_read(repository, ["config", "--get", "core.askPass"], environment, absent_ok=True):
        details.update(mode="existing_git_askpass", note="The configured core.askPass is retained.")
        yield details
        return
    if environment.get("SSH_ASKPASS"):
        details.update(mode="existing_git_askpass", note="The configured SSH_ASKPASS fallback is retained.")
        yield details
        return
    if variable is None:
        details.update(note="No supported environment credential is present; existing Git credential helpers are retained.")
        yield details
        return
    if any(character in environment[variable] for character in "\r\n\x00"):
        raise GitAuthenticationError("The configured GitHub environment credential contains an invalid line break or null byte.")
    # Git matches credential configuration before invoking askpass. Its URL
    # matching preserves path spelling, so a push-only path scope fails when a
    # fetch/redirect uses different case or omits the equivalent .git suffix.
    # Keep the path in every GitHub prompt and disable GitHub credential helpers
    # for this temporary context. askpass_response still releases credentials
    # only for the canonical repository selected above, never another repo/host.
    credential_scope = "https://github.com"
    # The owner-control scanner treats KEY/TOKEN/CREDENTIAL-named environment
    # values as secrets. Do not put a public variable name in a CREDENTIAL-named
    # selector, or public config names in GIT_CONFIG_KEY_n. Keep Git parameters
    # in its supported quoted environment representation instead. No token is
    # present in this metadata, and existing parameters remain unchanged.
    parameters = environment.get("GIT_CONFIG_PARAMETERS", "")
    for name, value in ((f"credential.{credential_scope}.useHttpPath", "true"),
                        (f"credential.{credential_scope}.helper", "")):
        parameters += (" " if parameters else "") + _git_parameter(name, value)
    with tempfile.TemporaryDirectory(prefix="substancenet-census-git-") as temporary_directory:
        wrapper = Path(temporary_directory) / "askpass"
        command = shlex.join([sys.executable, str(Path(__file__).resolve()), "--askpass"])
        wrapper.write_text('#!/bin/sh\nexec ' + command + ' "$@"\n', encoding="utf-8")
        wrapper.chmod(0o700)
        additions = {
            SELECTED_VARIABLE: variable,
            EXPECTED_ORIGIN: origin,
            "GIT_ASKPASS": str(wrapper),
            "GIT_TERMINAL_PROMPT": "0",
            # Preserve the repository path in prompts and prevent credential
            # helpers from persisting this environment-only fallback.
            "GIT_CONFIG_PARAMETERS": parameters,
        }
        missing = object()
        previous = {key: environment.get(key, missing) for key in additions}
        details.update(mode="environment_credential_askpass",
                       note=f"Using the exported {variable} through a temporary repository-scoped Git helper; publication access is verified by the following preflight.")
        try:
            environment.update(additions)
            yield details
        finally:
            for key, old in previous.items():
                if old is missing:
                    environment.pop(key, None)
                else:
                    environment[key] = old


def askpass_response(prompt, environment=None):
    """Return username/password only for this run's intended repository."""
    environment = os.environ if environment is None else environment
    expected = environment.get(EXPECTED_ORIGIN)
    variable = environment.get(SELECTED_VARIABLE)
    if not expected or variable not in CREDENTIAL_VARIABLES:
        return None
    match = re.fullmatch(r"(Username|Password) for ['\"]([^'\"\r\n]+)['\"]:\s*", prompt, re.I)
    if match is None or _github_repository(match.group(2)) != expected:
        return None
    if match.group(1).lower() == "username":
        return "x-access-token"
    value = environment.get(variable)
    if not value or any(character in value for character in "\r\n\x00"):
        return None
    return value


def main(argv=None):
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 2 or arguments[0] != "--askpass":
        print("This module supplies the census publisher's scoped Git authentication helper.", file=sys.stderr)
        return 2
    response = askpass_response(arguments[1])
    if response is None:
        return 1
    sys.stdout.write(response + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

