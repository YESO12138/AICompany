---
description: "Git 工作流程和提交规范"
nanobot:
  always: true
---

# Git Workflow

## 分支策略

### Git Flow
```
main (生产)
  └── develop (开发)
        ├── feature/user-auth
        ├── feature/api-v2
        └── bugfix/login-error
```

### 分支命名
```
feature/xxx  - 新功能
bugfix/xxx   - Bug 修复
hotfix/xxx   - 紧急修复
release/x.x  - 发布分支
```

## 提交规范

### Conventional Commits
```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### 提交类型
| 类型 | 说明 | 示例 |
|------|------|------|
| feat | 新功能 | feat(auth): add OAuth login |
| fix | Bug 修复 | fix(api): handle null response |
| docs | 文档更新 | docs: update README |
| style | 代码格式 | style: format with black |
| refactor | 重构 | refactor: extract user service |
| test | 测试 | test: add login unit tests |
| chore | 杂项 | chore: update dependencies |
| perf | 性能优化 | perf: optimize query |

### 提交示例
```
feat(auth): 添加 OAuth2.0 登录支持

- 支持 Google OAuth 登录
- 支持 GitHub OAuth 登录
- 添加用户绑定逻辑

Closes #123
```

## 工作流程

### 功能开发
```bash
# 1. 创建分支
git checkout -b feature/user-profile

# 2. 开发（TDD 循环）
# - 编写测试
# - 实现代码
# - 重构

# 3. 提交
git add .
git commit -m "feat(profile): add user profile page"

# 4. 推送
git push -u origin feature/user-profile

# 5. 创建 PR
gh pr create --title "feat: 用户资料页面" --body "..."
```

### Bug 修复
```bash
# 1. 创建修复分支
git checkout -b bugfix/login-error

# 2. 编写失败的测试
# 3. 修复代码
# 4. 确保测试通过

# 5. 提交
git commit -m "fix(auth): handle empty email"

# 6. 推送并创建 PR
git push -u origin bugfix/login-error
gh pr create
```

### 紧急修复
```bash
# 1. 从 main 创建 hotfix 分支
git checkout main
git pull
git checkout -b hotfix/critical-security

# 2. 修复问题
# 3. 提交
git commit -m "fix(security): patch XSS vulnerability"

# 4. 合并到 main 和 develop
git checkout main
git merge hotfix/critical-security
git checkout develop
git merge hotfix/critical-security

# 5. 打标签
git tag -a v1.2.1 -m "Hotfix: Security patch"
```

## Pull Request

### PR 模板
```markdown
## 变更说明
<!-- 描述这个 PR 做了什么 -->

## 变更类型
- [ ] 新功能 (feat)
- [ ] Bug 修复 (fix)
- [ ] 重构 (refactor)
- [ ] 文档更新 (docs)
- [ ] 其他: ___

## 测试计划
- [ ] 单元测试已添加/更新
- [ ] 集成测试已添加/更新
- [ ] 手动测试完成

## 检查清单
- [ ] 代码符合项目风格指南
- [ ] 自我审查完成
- [ ] 文档已更新
- [ ] 无新增警告
- [ ] 测试覆盖率 >= 80%

## 相关 Issue
Closes #

## 截图（如适用）
<!-- UI 变更截图 -->
```

### Code Review 检查点
```markdown
## 功能正确性
- [ ] 实现符合需求
- [ ] 边界条件处理
- [ ] 错误处理完善

## 代码质量
- [ ] 代码可读性
- [ ] 命名清晰
- [ ] 无重复代码
- [ ] 函数/方法长度适中

## 测试
- [ ] 测试覆盖核心逻辑
- [ ] 测试用例有意义
- [ ] 边界条件有测试

## 安全
- [ ] 无硬编码密钥
- [ ] 输入已验证
- [ ] 权限检查正确

## 性能
- [ ] 无 N+1 查询
- [ ] 资源正确释放
- [ ] 无阻塞操作
```

## Git 配置

### 基础配置
```bash
# 用户信息
git config --global user.name "Your Name"
git config --global user.email "your@email.com"

# 默认分支名
git config --global init.defaultBranch main

# 撤销时保留修改
git config --global pull.rebase false

# 自动转换换行符
git config --global core.autocrlf input
```

### 别名配置
```bash
# 常用别名
git config --global alias.co checkout
git config --global alias.br branch
git config --global alias.ci commit
git config --global alias.st status
git config --global alias.lg "log --oneline --graph --all"
git config --global alias.undo "reset HEAD~1"
```

### Git Ignore
```
# Python
__pycache__/
*.py[cod]
.env
.venv/
*.egg-info/
dist/
build/

# IDE
.vscode/
.idea/
*.swp

# 测试
.coverage
htmlcov/
.pytest_cache/

# 系统文件
.DS_Store
Thumbs.db
```

## 常用命令

### 撤销操作
```bash
# 撤销暂存
git restore --staged <file>

# 撤销工作区修改
git restore <file>

# 修改最后一次提交
git commit --amend

# 撤销提交（保留修改）
git reset --soft HEAD~1

# 撤销提交（丢弃修改）
git reset --hard HEAD~1
```

### 查看历史
```bash
# 查看提交历史
git log --oneline --graph

# 查看文件变更
git diff HEAD~1

# 查看谁修改了
git blame <file>

# 搜索提交
git log --grep="关键词"
```

### 分支操作
```bash
# 查看所有分支
git branch -a

# 删除本地分支
git branch -d feature/xxx

# 删除远程分支
git push origin --delete feature/xxx

# 重命名分支
git branch -m old-name new-name
```

### 暂存工作
```bash
# 暂存当前工作
git stash

# 暂存并添加说明
git stash save "WIP: feature"

# 查看暂存列表
git stash list

# 恢复暂存
git stash pop

# 恢复特定暂存
git stash apply stash@{0}
```

## 钩子配置

### Pre-commit Hook
```bash
#!/bin/bash
# .git/hooks/pre-commit

# 运行 lint
ruff check .

# 运行测试
pytest --lf

# 检查是否有大文件
find . -type f -size +10M -exec ls -lh {} \; | grep -v ".git"
```

### Pre-push Hook
```bash
#!/bin/bash
# .git/hooks/pre-push

# 运行完整测试
pytest --cov=app

# 安全检查
bandit -r app/

echo "✅ Pre-push checks passed"
```