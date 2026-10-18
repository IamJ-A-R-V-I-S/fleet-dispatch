# Publish this starter to GitHub

The GitHub integration is not available in the current Arena chat, so this workspace cannot create the remote repository directly. The files are Git-ready; create a **private** GitHub repository named `fleet-dispatch` (without initializing it with a README/license), then from this folder run:

```bash
git init
git add .
git commit -m "chore: initialize fleet dispatch starter"
git branch -M main
git remote add origin git@github.com:YOUR_GITHUB_USER/fleet-dispatch.git
git push -u origin main
```

If using HTTPS instead of SSH, use GitHub's supported credential manager/token flow. Never paste a token into a source file, chat, command that will be saved in shell history, or `.env` committed to Git.

After the first push:

1. Keep the repository private until an owner decides otherwise.
2. Add branch protection for `main` (require CI and review when there are collaborators).
3. Add production values only as GitHub Actions secrets or on the VPS. Never commit them.
4. Add an issue for each item in `docs/KNOWN_ISSUES.md`; close an item only with a test or written risk acceptance.
