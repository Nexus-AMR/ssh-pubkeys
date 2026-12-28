# ssh-pubkeys
Public SSH keys for access to NexusAMR resources/systems

## Adding a key
Open a pull request that adds the public key as a `.pub` file, such as
`admin-keys/patrick-laptop-l_ed25519.pub`. Never add a private key: this
repository is public.

## Key check
Every pull request runs the `Valid keys` check, which tests every key file
with `ssh-keygen`. It fails on a key that is cut off or altered, an empty
file, a private key, or a file that isn't named `.pub`. To run it yourself,
`git add` the key, then:

```bash
python3 .github/scripts/check_keys.py
```

The `main-checks` ruleset refuses a merge until the check passes. It is
separate from `Protect-Main-Merge` because the team that may merge bypasses
every rule in that one; nobody bypasses `main-checks`.
[Its settings](.github/rulesets/main-checks.json) are kept here as a copy:
changing the file does not change the ruleset.
