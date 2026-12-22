# Caveman

Find command-line tools on GitHub, compare releases, and download a specific file with a verified SHA-256 checksum.

## Get started

Run these commands from the root of `elites`. The Caveman cloud environment provides Python 3.11+ and an authenticated [GitHub CLI](https://cli.github.com/). On another machine, install both and run `gh auth login` if needed. Caveman uses only the Python standard library.

### Find a tool

```sh
python3 caveman.py search 'ripgrep in:name'
```

Search returns up to ten public repositories that aren't archived. Use [GitHub search qualifiers](https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories) to narrow the results. For example, try `'json formatter language:Go'`.

### Check the project and release

```sh
python3 caveman.py inspect BurntSushi/ripgrep
gh repo view BurntSushi/ripgrep
```

`inspect` shows the repository URL, license, last push, archive status, and latest stable release with its filenames, sizes, and digests. Use `gh repo view` to read the project's README before choosing a tool.

### Download an exact version

For example, to get ripgrep 16.0.0 for 64-bit x86 Linux, inspect the tag and copy the exact asset name.

```sh
python3 caveman.py inspect BurntSushi/ripgrep --tag 16.0.0
python3 caveman.py fetch BurntSushi/ripgrep 16.0.0 ripgrep-16.0.0-x86_64-unknown-linux-musl.tar.gz
```

The file appears in `downloads/` only after its SHA-256 matches the digest GitHub reports for the asset. If the digest is missing or differs, Caveman discards the download. Existing files are preserved. Use `--output-dir PATH` to choose a different directory.

Fetching leaves the archive unopened. Check the publisher, license, and platform before installing or running a tool.
