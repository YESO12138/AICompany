---
description: "验证和质量检查循环"
nanobot:
  always: true
---

# Verification Loop

## 验证流程

### 持续验证循环
```
┌──────────────────────────────────────────────┐
│                                              │
│   编写代码 → 静态分析 → 单元测试 → 集成测试  │
│      ↑                                    │  │
│      └──────────── 修复问题 ←──────────────┘  │
│                                              │
└──────────────────────────────────────────────┘
```

### 验证层级
| 层级 | 工具 | 检查内容 |
|------|------|----------|
| L1 | 类型检查 | 类型正确性 |
| L2 | Lint | 代码风格、潜在问题 |
| L3 | 单元测试 | 逻辑正确性 |
| L4 | 集成测试 | 组件交互 |
| L5 | E2E 测试 | 用户流程 |
| L6 | 安全扫描 | 安全漏洞 |

## Python 项目验证

### 类型检查（mypy）
```bash
# 安装
pip install mypy

# 运行
mypy app/

# 配置 pyproject.toml
[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
ignore_missing_imports = true
```

### Lint（ruff）
```bash
# 安装
pip install ruff

# 检查
ruff check app/

# 自动修复
ruff check --fix app/

# 格式化
ruff format app/

# 配置 pyproject.toml
[tool.ruff]
line-length = 100
target-version = "py311"

select = [
    "E",   # pycodestyle errors
    "W",   # pycodestyle warnings
    "F",   # pyflakes
    "I",   # isort
    "B",   # flake8-bugbear
    "C4",  # flake8-comprehensions
    "UP",  # pyupgrade
]
```

### 测试（pytest）
```bash
# 运行测试
pytest

# 详细输出
pytest -v

# 覆盖率
pytest --cov=app --cov-report=html

# 并行
pytest -n auto

# 只运行修改的测试
pytest --lf
```

### 安全扫描（bandit）
```bash
# 安装
pip install bandit

# 运行
bandit -r app/

# 配置
[tool.bandit]
exclude_dirs = ["tests"]
skips = ["B101"]  # 跳过 assert 测试警告
```

## 预提交钩子

### 配置
```yaml
# .pre-commit-config.yaml
repos:
  # 代码格式化
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  # 类型检查
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.0
    hooks:
      - id: mypy
        args: [--strict]

  # 安全检查
  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.5
    hooks:
      - id: bandit
        args: ["-r", "app/"]

  # 密钥检测
  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.4.0
    hooks:
      - id: detect-secrets

  # 基础检查
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
```

### 安装
```bash
pip install pre-commit
pre-commit install
```

## CI/CD 验证流程

### GitHub Actions
```yaml
name: Verification

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install ruff
      - run: ruff check app/

  type-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install mypy
      - run: mypy app/

  test:
    runs-on: ubuntu-latest
    services:
      mysql:
        image: mysql:8
        env:
          MYSQL_ROOT_PASSWORD: test
        ports:
          - 3306:3306
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pytest --cov=app --cov-fail-under=80

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install bandit
      - run: bandit -r app/

  # 所有检查通过后才能合并
  all-pass:
    needs: [lint, type-check, test, security]
    runs-on: ubuntu-latest
    steps:
      - run: echo "All checks passed!"
```

## 质量门禁

### 代码合并条件
```markdown
## 必须通过
- [ ] ruff check 无错误
- [ ] mypy 类型检查通过
- [ ] pytest 测试通过率 100%
- [ ] 测试覆盖率 >= 80%
- [ ] bandit 安全扫描无 HIGH 级别问题

## 建议通过
- [ ] 代码复杂度 <= 10
- [ ] 文档覆盖率 >= 50%
```

### 分支保护规则
```yaml
# GitHub 分支保护
required_status_checks:
  strict: true
  contexts:
    - lint
    - type-check
    - test
    - security

enforce_admins: true
required_pull_request_reviews:
  required_approving_review_count: 1
```

## 验证脚本

### 本地验证脚本
```bash
#!/bin/bash
# scripts/verify.sh

set -e

echo "🔍 Running lint..."
ruff check app/

echo "🔍 Running type check..."
mypy app/

echo "🔍 Running tests..."
pytest --cov=app --cov-report=term-missing

echo "🔍 Running security scan..."
bandit -r app/

echo "✅ All checks passed!"
```

### 快速验证
```bash
#!/bin/bash
# scripts/quick-verify.sh

# 只检查修改的文件
CHANGED_FILES=$(git diff --name-only --cached | grep '\.py$')

if [ -z "$CHANGED_FILES" ]; then
    echo "No Python files changed"
    exit 0
fi

echo "Checking: $CHANGED_FILES"
ruff check $CHANGED_FILES
mypy $CHANGED_FILES
pytest --lf
```

## 故障排查

### 常见问题

#### mypy 类型错误
```
error: Incompatible return value type (got "None", expected "str")
```
解决：添加返回类型注解或处理 None 情况

#### ruff 格式错误
```
E501 Line too long (100 > 88)
```
解决：调整 line-length 或拆分长行

#### 测试覆盖率不足
```
TOTAL      100    20    80%
```
解决：添加缺失的测试用例

#### bandit 安全警告
```
B106: Hardcoded password
```
解决：使用环境变量或密钥管理