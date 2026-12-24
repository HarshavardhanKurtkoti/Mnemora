"""Provision a random workspace key in a private local terminal. No files are written."""
import argparse
import hashlib
import json
import re
import secrets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace")
    parser.add_argument("role", choices=("editor", "viewer"))
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", args.workspace):
        parser.error("Use 1–32 lowercase letters, digits, _ or - and start with a letter.")
    key = secrets.token_urlsafe(32)
    digest = hashlib.sha256(key.encode()).hexdigest()
    print("Private key (store securely, shown once):", key)
    print("Append this object to the server's WORKSPACE_KEYS JSON array:")
    print(json.dumps({"workspace": args.workspace, "role": args.role, "digest": digest}))


if __name__ == "__main__":
    main()
