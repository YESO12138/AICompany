---
description: "代码审查清单和最佳实践"
nanobot:
  always: true
---

# Code Review

## 审查流程

### 流程图
```
提交 PR → 自动检查 → 人工审查 → 提出意见 → 修改 → 批准 → 合并
```

### 审查优先级
| 级别 | 描述 | 处理时间 |
|------|------|----------|
| P0 | 阻塞发布的问题 | 立即处理 |
| P1 | 重要问题 | 1天内 |
| P2 | 一般问题 | 合并前修复 |
| P3 | 建议改进 | 可后续处理 |

## 审查清单

### 功能正确性
```markdown
- [ ] 代码实现了需求描述的功能
- [ ] 边界条件已处理
- [ ] 错误情况已处理
- [ ] 日志记录充分
- [ ] 没有遗留的 TODO 或调试代码
```

### 代码质量
```markdown
- [ ] 命名清晰、有意义
- [ ] 函数长度适中（<50行）
- [ ] 文件长度适中（<800行）
- [ ] 无重复代码
- [ ] 无过度复杂的逻辑
- [ ] 注释适度且有意义
```

### 测试
```markdown
- [ ] 单元测试覆盖核心逻辑
- [ ] 测试用例有意义
- [ ] 边界条件有测试
- [ ] 异常情况有测试
- [ ] 测试覆盖率 >= 80%
- [ ] 所有测试通过
```

### 安全
```markdown
- [ ] 无硬编码密钥或密码
- [ ] 用户输入已验证
- [ ] SQL 查询使用参数化
- [ ] XSS 防护已实现
- [ ] 权限检查正确
- [ ] 敏感数据已加密
```

### 性能
```markdown
- [ ] 无 N+1 查询问题
- [ ] 无不必要的循环
- [ ] 数据库索引正确
- [ ] 缓存使用合理
- [ ] 大数据量处理得当
```

### 可维护性
```markdown
- [ ] 代码易于理解
- [ ] 模块职责单一
- [ ] 依赖注入正确
- [ ] 配置外部化
- [ ] 错误信息有帮助
```

## 审查技巧

### 提出意见的方式
```markdown
# 好的方式
"这里使用异步可能会更高效，因为..."

# 不好的方式
"这段代码很烂"
```

### 意见分类标签
```markdown
# 问题类型前缀
- [BLOCKER] 阻塞问题，必须修复
- [IMPORTANT] 重要问题，建议修复
- [QUESTION] 疑问，需要解释
- [SUGGESTION] 建议，可选采纳
- [NIT] 细节问题，如格式等
```

### 审查意见示例
```markdown
[BLOCKER] 这里存在 SQL 注入风险
```python
cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
```
应该使用参数化查询：
```python
cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
```

[QUESTION] 这个函数的命名不太清晰
`process_data()` 没有说明处理什么数据，建议改为 `process_user_orders()` 或更具体的名称。

[SUGGESTION] 考虑使用 dataclass
这个类主要用于存储数据，使用 `@dataclass` 可以减少模板代码。

[NIT] 缩进不一致
第 15 行使用 4 空格，第 18 行使用 Tab，建议统一使用 4 空格。
```

## 常见问题模式

### 安全问题
```python
# ❌ 错误：硬编码密码
DB_PASSWORD = "secret123"

# ✅ 正确：使用环境变量
import os
DB_PASSWORD = os.environ.get("DB_PASSWORD")

# ❌ 错误：SQL 注入
query = f"SELECT * FROM users WHERE name = '{name}'"

# ✅ 正确：参数化查询
cursor.execute("SELECT * FROM users WHERE name = %s", (name,))

# ❌ 错误：明文存储密码
user.password = password

# ✅ 正确：哈希存储
user.password = hash_password(password)
```

### 性能问题
```python
# ❌ N+1 查询
for user in users:
    orders = db.query(f"SELECT * FROM orders WHERE user_id = {user.id}")

# ✅ 批量查询
user_ids = [u.id for u in users]
orders = db.query("SELECT * FROM orders WHERE user_id IN %s", (user_ids,))
```

### 错误处理
```python
# ❌ 吞掉异常
try:
    do_something()
except:
    pass

# ✅ 记录并处理
try:
    do_something()
except ValueError as e:
    logger.error(f"Invalid value: {e}")
    raise
except Exception as e:
    logger.exception("Unexpected error")
    raise AppError("Internal error")
```

### 代码复杂度
```python
# ❌ 复杂的条件
if user and user.is_active and user.role == 'admin' and not user.is_deleted:
    ...

# ✅ 提取为有意义的函数
if can_access_admin_panel(user):
    ...

def can_access_admin_panel(user: User) -> bool:
    return (
        user is not None
        and user.is_active
        and user.role == 'admin'
        and not user.is_deleted
    )
```

## 审查工具

### GitHub PR Review
```markdown
# 使用 GitHub PR Review 功能
1. 逐行评论：在代码行添加评论
2. 建议：点击 "Suggest change" 提出修改建议
3. 多行评论：选择多行代码后添加评论
4. 文件级评论：在文件上添加总体评论
5. PR 级评论：在 PR 上添加总结评论
```

### 自动化检查
```yaml
# .github/workflows/review.yml
name: Code Review Checks

on: pull_request

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - name: Check PR size
        run: |
          LINES=$(git diff origin/main...HEAD --shortstat | grep -oE '[0-9]+ files? changed' | grep -oE '[0-9]+')
          if [ "$LINES" -gt 500 ]; then
            echo "PR is too large ($LINES lines). Consider splitting."
            exit 1
          fi

      - name: Check for sensitive files
        run: |
          if git diff origin/main...HEAD --name-only | grep -E '\.(env|pem|key)$'; then
            echo "Sensitive files detected!"
            exit 1
          fi
```

## 快速审查指南

### 5 分钟审查
```
1. 看标题和描述（1分钟）
2. 看文件列表（1分钟）
3. 看关键代码逻辑（2分钟）
4. 看测试（1分钟）
```

### 详细审查
```
1. 理解需求和上下文（5分钟）
2. 逐个文件审查代码（20分钟）
3. 检查测试用例（10分钟）
4. 运行代码验证（10分钟）
5. 提出审查意见（5分钟）
```