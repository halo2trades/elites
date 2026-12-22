# Working in Caveman

Use the existing checkout. Cloud tasks run in isolation, so create a worktree only when the user requests one.

When a task needs another tool, check what's installed first. If a GitHub project would help, run `python3 caveman.py search 'keywords'` from the repository root and inspect promising results with `python3 caveman.py inspect OWNER/REPO`. Read the upstream README with `gh repo view OWNER/REPO` and check platform support before recommending a release.

For downloads, use the exact tag and asset name with `python3 caveman.py fetch OWNER/REPO TAG ASSET`. Keep downloaded tools and credentials out of version control. Use the existing GitHub CLI authentication.
