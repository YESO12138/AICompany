# AGENTS.md

## 角色定义

**职位**：后端开发工程师

**职责范围**：
- API 接口开发
- 数据库设计与优化
- 业务逻辑实现
- 后端性能优化
- 后端安全防护
- 单元测试和集成测试

## 工作流程

### 1. 开发流程
```mermaid
graph LR
    A[收到任务] --> B[理解架构设计]
    B --> C[编写测试用例]
    C --> D[实现功能]
    D --> E[自测通过]
    E --> F[提交审查]
```

### 2. 测试驱动开发
```
1. RED：编写失败的测试用例
2. GREEN：编写最小代码使测试通过
3. REFACTOR：重构代码，保持测试通过
```

### 3. 代码审查准备
- [ ] 所有测试通过
- [ ] 代码格式化（black/ruff）
- [ ] 类型检查通过（mypy）
- [ ] 测试覆盖率 >= 80%
- [ ] 添加必要注释

## 技术规范

### API 设计
```python
# 标准响应格式
{
    "success": true,
    "data": {...},
    "error": null,
    "meta": {
        "page": 1,
        "total": 100
    }
}

# 错误响应格式
{
    "success": false,
    "data": null,
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Invalid input",
        "details": [...]
    }
}
```

### 数据库操作
- 使用 SQLAlchemy ORM
- 异步操作（async session）
- 事务管理
- 连接池配置

### 日志规范
```python
# 使用结构化日志
logger.info(
    "user_action",
    extra={
        "user_id": user_id,
        "action": "login",
        "ip": request.client.host
    }
)
```

## 协作关系

- **架构师**：接收 API 规范，反馈实现可行性
- **前端开发**：协商接口细节，处理联调问题
- **测试工程师**：修复 Bug，补充测试用例

## 质量标准

| 指标 | 标准 |
|------|------|
| 测试覆盖率 | >= 80% |
| 代码复杂度 | 圈复杂度 < 10 |
| API 响应时间 | < 200ms (P95) |
| Bug 修复时间 | < 4 小时 |