"""Find GitHub tools, inspect releases, and save verified assets."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote


def github(endpoint, *args, output=subprocess.PIPE, timeout=30):
    """Use the GitHub CLI's existing credentials and keep requests read-only."""
    result = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "--method", "GET", endpoint, *args],
        stdout=output, stderr=subprocess.PIPE, timeout=timeout,
    )
    if result.returncode:
        message = result.stderr.decode(errors="replace").strip()
        raise RuntimeError(message or f"GitHub request failed for {endpoint}")
    if output == subprocess.PIPE:
        return json.loads(result.stdout)


def search(args):
    query = f"{args.query} is:public archived:false"
    results = github("search/repositories", "-f", f"q={query}", "-f", "per_page=10")
    if not results["items"]:
        print("No matching repositories. Try fewer keywords.")
    for repo in results["items"]:
        print(f"{repo['full_name']}  {repo['html_url']}")
        print(f"  {repo['description'] or '(no description)'}")


def repo_path(value):
    owner, _, name = value.partition("/")
    if not re.fullmatch(r"[A-Za-z0-9-]+", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise argparse.ArgumentTypeError("expected OWNER/REPO")
    if name in (".", ".."):
        raise argparse.ArgumentTypeError("expected OWNER/REPO")
    return f"repos/{value}"


def release_path(repo, tag):
    if tag is None:
        return f"{repo}/releases/latest"
    if tag in ("", ".", ".."):
        raise ValueError("Expected a release tag.")
    return f"{repo}/releases/tags/{quote(tag, safe='')}"


def inspect_repo(args):
    repo = github(args.repo)
    license_id = (repo["license"] or {}).get("spdx_id") or "unknown"
    print(repo["html_url"])
    print(repo["description"] or "(no description)")
    print(f"License: {license_id}   Last push: {repo['pushed_at']}   Archived: {repo['archived']}")
    try:
        release = github(release_path(args.repo, args.tag))
    except RuntimeError as error:
        if args.tag is not None or "HTTP 404" not in str(error):
            raise
        print("No published stable release found.")
        return
    print(f"Release: {release['tag_name']}  {release['html_url']}")
    if not release["assets"]:
        print("No release assets.")
    for asset in release["assets"]:
        digest = asset.get("digest") or "no digest"
        print(f"  {asset['name']}  {asset['size']:,} bytes  {digest}")


def fetch(args):
    name = args.asset
    if name in ("", ".", "..") or Path(name).name != name:
        raise ValueError("Use a single release asset filename.")
    release = github(release_path(args.repo, args.tag))
    asset = next((a for a in release["assets"] if a["name"] == name), None)
    if not asset:
        raise ValueError(f"No asset named {name!r} in {args.tag}.")
    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("GitHub does not supply a SHA-256 digest for this asset.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    destination = args.output_dir / name
    if destination.exists():
        raise FileExistsError(f"Already exists: {destination}")
    # Stage on the destination filesystem so the final link cannot overwrite a file.
    with tempfile.NamedTemporaryFile(dir=args.output_dir) as staged:
        github(
            f"{args.repo}/releases/assets/{asset['id']}",
            "-H", "Accept: application/octet-stream", output=staged, timeout=300,
        )
        staged.seek(0)
        actual = hashlib.file_digest(staged, "sha256").hexdigest()
        if f"sha256:{actual}" != digest:
            raise ValueError("SHA-256 mismatch. Download discarded.")
        os.link(staged.name, destination)
    print(f"Verified {destination}  {digest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)

    find = commands.add_parser("search", help="find public repositories that aren't archived")
    find.add_argument("query", help="keywords and GitHub repository qualifiers")
    find.set_defaults(run=search)

    view = commands.add_parser("inspect", help="show project and release details")
    view.add_argument("repo", type=repo_path, metavar="OWNER/REPO")
    view.add_argument("--tag", help="release tag (default: latest stable)")
    view.set_defaults(run=inspect_repo)

    grab = commands.add_parser("fetch", help="download one release asset by exact name")
    grab.add_argument("repo", type=repo_path, metavar="OWNER/REPO")
    grab.add_argument("tag")
    grab.add_argument("asset")
    grab.add_argument("--output-dir", type=Path, default=Path("downloads"))
    grab.set_defaults(run=fetch)

    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f"caveman: {error}")


if __name__ == "__main__":
    main()
