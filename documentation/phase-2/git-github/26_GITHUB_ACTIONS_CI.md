# 26 GitHub Actions CI

`.github/workflows/ci.yml` defines frontend and backend jobs. Frontend installs with `npm ci` and runs `npm run build`. Backend creates a Python 3.14 environment, installs requirements and runs pytest.

The workflow requires no paid AI key or live provider. It has not been executed by GitHub because no repository remote/workflow run exists locally.