# 27 Branching and Version Control

Recommended conventions:
- `main`: stable reviewed code.
- `develop`: optional integration branch.
- `feature/<topic>`: product work.
- `fix/<topic>`: defect work.
- `hotfix/<topic>`: urgent reviewed production fix.

A solo project may use `main` plus short feature branches until team collaboration requires more complexity.

`.gitignore` excludes local environments, secrets, caches, dependencies, build output, logs and test artifacts. `.gitattributes` normalizes text with CRLF for Windows scripts.