# 25 Git and GitHub Workflow

Git 2.56.1 and a local repository exist. The repository has no commits or remote; pushing was not performed.

Beginner workflow:
1. `git status --short --branch`
2. `git diff --stat` and review changed files.
3. `git add <selected files>`
4. `git diff --cached --check`
5. `git commit -m "Describe the foundation change"`
6. Add a remote only after authorization.
7. Create feature branches and open pull requests.

No reset or destructive history operation has been performed.