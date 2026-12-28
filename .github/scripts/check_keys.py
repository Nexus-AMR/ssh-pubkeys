#!/usr/bin/env python3
"""Fail if any key file in this repository is not a valid SSH public key.

Every tracked file counts as a key file unless NOT_KEYS or NOT_KEY_DIRS lists
it, so a key saved under an unexpected name or folder is still checked.

ssh-keygen decides whether a key is valid. It gets one line at a time because,
given a whole file, it skips broken lines as long as one key is good. The
checks before it cover what it accepts but we must not: private keys,
certificates and authorized_keys options.

File contents are never printed: this repository's logs are public, and the
file might be a private key.
"""

import os
import subprocess
import sys

NOT_KEYS = {"README.md"}
NOT_KEY_DIRS = (".github/",)

KEY_TYPES = {
    b"ssh-ed25519",
    b"ssh-rsa",
    b"ecdsa-sha2-nistp256",
    b"ecdsa-sha2-nistp384",
    b"ecdsa-sha2-nistp521",
    b"sk-ssh-ed25519@openssh.com",
    b"sk-ecdsa-sha2-nistp256@openssh.com",
}


def check_line(line):
    """Return what is wrong with one key line, or None."""
    if line.split(None, 1)[0] not in KEY_TYPES or line[:1].isspace():
        return "does not start with a supported key type, such as ssh-ed25519"
    result = subprocess.run(
        ["ssh-keygen", "-l", "-f", "-"], input=line + b"\n", capture_output=True
    )
    if result.returncode != 0:
        return "is not a valid public key (ssh-keygen cannot read it; is it cut off or altered?)"
    return None


def check_file(path):
    """Return a list of (line number, problem) for one file."""
    if os.path.islink(path) or not os.path.isfile(path):
        return [(1, "is not a regular file")]
    with open(path, "rb") as f:
        data = f.read()

    # Without its NULs, a UTF-16 private key is still recognised.
    if b"PRIVATE KEY" in data.replace(b"\0", b"") or data.startswith(b"PuTTY-User-Key-File"):
        return [(1, "is a PRIVATE key. This repository is public: treat the key as leaked and replace it")]
    if not path.endswith(".pub"):
        return [(1, "is not named .pub (a file that is not a key belongs in NOT_KEYS in .github/scripts/check_keys.py)")]
    if b"\0" in data:
        return [(1, "is not plain text (saved as UTF-16? Save it as UTF-8 or ASCII)")]

    problems = []
    keys = 0
    for number, line in enumerate(data.split(b"\n"), 1):
        line = line.rstrip()
        if not line or line.startswith(b"#"):
            continue
        keys += 1
        problem = check_line(line)
        if problem:
            problems.append((number, problem))
    if not keys:
        problems.append((1, "contains no key"))
    return problems


def escape(text):
    """Escape a file name for a GitHub Actions workflow command."""
    for char, code in (("%", "%25"), ("\r", "%0D"), ("\n", "%0A"), (":", "%3A"), (",", "%2C")):
        text = text.replace(char, code)
    return text


def main():
    tracked = subprocess.run(["git", "ls-files", "-z"], stdout=subprocess.PIPE, check=True).stdout
    paths = [os.fsdecode(p) for p in tracked.split(b"\0") if p]
    paths = [p for p in paths if p not in NOT_KEYS and not p.startswith(NOT_KEY_DIRS)]

    bad = 0
    for path in paths:
        problems = check_file(path)
        bad += bool(problems)
        name = escape(os.fsencode(path).decode("utf-8", "replace"))
        for number, problem in problems:
            print(f"::error file={name},line={number}::{name} line {number} {problem}")
    print(f"Checked {len(paths)} key files: {bad} with problems.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
