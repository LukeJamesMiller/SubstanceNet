#!/usr/bin/env python3
"""Send live owner direction to the existing SubstanceNet census."""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

from substancenet_census_controls import (
    DEFAULT_SETTINGS, SUPPORTED_CREDENTIALS, CensusControls,
    safe_text, update_local_controls, update_private_credential,
)


def repository_state(repository):
    result = subprocess.run(["git", "-C", str(repository), "remote", "get-url", "origin"], capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError("--repo must identify the existing SubstanceNet checkout.")
    remote = result.stdout.strip()
    if remote.casefold().startswith("git@github.com:"):
        identity = "github.com/" + remote.split(":", 1)[1].strip("/").removesuffix(".git").lower()
    else:
        parsed = urlsplit(remote)
        if parsed.hostname and parsed.hostname.lower() == "github.com":
            if parsed.password or (parsed.username and parsed.scheme != "ssh") or parsed.query or parsed.fragment:
                raise ValueError("Keep credentials out of the Git origin URL.")
            identity = "github.com/" + parsed.path.strip("/").removesuffix(".git").lower()
        else:
            identity = remote
    return Path.home() / ".substancenet-runtime" / hashlib.sha256(identity.encode()).hexdigest()[:16]


def parser():
    result = argparse.ArgumentParser(description=__doc__, epilog="Local fields override GitHub controls until cleared. The running census acknowledges applied changes in --status and GitHub progress. No restart is required.")
    result.add_argument("--repo", type=Path, default=Path.home() / "SubstanceNet")
    result.add_argument("--state-directory", type=Path, help=argparse.SUPPRESS)
    commands = result.add_subparsers(dest="command", required=True)
    setting = commands.add_parser("set", help="Set a live runtime control, e.g. set budget_usd 20; set max_model_calls none; set action pause.")
    setting.add_argument("name", help="Supported controls: " + ", ".join(DEFAULT_SETTINGS))
    setting.add_argument("value")
    clear = commands.add_parser("clear", help="Return a local setting to GitHub/default control.")
    clear.add_argument("name", nargs="?")
    clear.add_argument("--all", action="store_true", help="Clear all local settings, instructions, and answers; retain private credentials.")
    instruction = commands.add_parser("instruct", help="Set current free-form owner instructions; an empty string clears local prose.")
    instruction.add_argument("text", nargs="?")
    instruction.add_argument("--file", type=Path)
    answer = commands.add_parser("answer", help="Answer a live question, e.g. answer Q-045 'Proceed with the stated approach'.")
    answer.add_argument("identifier")
    answer.add_argument("text", nargs="?")
    answer.add_argument("--file", type=Path)
    credential = commands.add_parser("credentials", help="Privately replace a credential through a hidden prompt; never put values in arguments or GitHub.")
    credential.add_argument("name", choices=sorted(SUPPORTED_CREDENTIALS))
    commands.add_parser("status", help="Read requested local direction and the last applied revision.")
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        state = args.state_directory.expanduser().resolve() if args.state_directory else repository_state(args.repo.expanduser().resolve())
        if args.command == "set":
            result = update_local_controls(state, settings={args.name: args.value})
        elif args.command == "clear":
            if not args.all and not args.name:
                raise ValueError("Specify the local setting to clear, or --all.")
            result = update_local_controls(state, clear="all" if args.all else args.name)
        elif args.command in {"instruct", "answer"}:
            if args.file is not None and args.text is not None:
                raise ValueError("Supply text or --file, not both.")
            text = args.file.expanduser().read_text(encoding="utf-8") if args.file else args.text
            if text is None:
                raise ValueError("Supply instruction/answer text or --file.")
            result = update_local_controls(state, instructions=text) if args.command == "instruct" else update_local_controls(state, answer=(args.identifier, text))
        elif args.command == "credentials":
            value = getpass.getpass(args.name + " (hidden; blank removes the private value): ")
            result = update_private_credential(state, args.name, value)
        else:
            # Status is read-only. It must not claim the agent applied a setting.
            result = {}
            for label, relative in (("requested_local", "owner-controls.json"), ("last_read", "controls-requested.json"),
                                    ("last_applied", "controls-applied.json"), ("instruction_review", "instructions-applied.json")):
                path = state / "census" / relative
                result[label] = json.loads(path.read_text()) if path.is_file() else None
            if result["requested_local"]:
                result["requested_local"].pop("instructions", None)
                result["requested_local"].pop("answers", None)
        print(json.dumps(result, indent=2))
        if args.command != "status":
            print("Owner direction saved. The running census will acknowledge it at its next control poll.")
        return 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(safe_text(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
