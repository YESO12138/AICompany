---
description: "RESTful API 设计规范"
nanobot:
  always: true
---

# API Design

## RESTful 设计原则

### URL 设计
```
# 资源命名（名词复数）
GET    /api/v1/users          # 获取用户列表
GET    /api/v1/users/{id}     # 获取单个用户
POST   /api/v1/users          # 创建用户
PUT    /api/v1/users/{id}     # 更新用户
DELETE /api/v1/users/{id}     # 删除用户

# 子资源
GET    /api/v1/users/{id}/orders  # 用户的订单

# 过滤、排序、分页
GET    /api/v1/users?status=active&sort=-created_at&page=1&limit=20
```

### HTTP 方法语义
| 方法 | 幂等 | 安全 | 用途 |
|------|------|------|------|
| GET | Yes | Yes | 获取资源 |
| POST | No | No | 创建资源 |
| PUT | Yes | No | 完整更新 |
| PATCH | No | No | 部分更新 |
| DELETE | Yes | No | 删除资源 |

## 响应格式

### 成功响应
```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "John"
  },
  "meta": {
    "page": 1,
    "total": 100,
    "limit": 20
  }
}
```

### 错误响应
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Validation failed",
    "details": [
      {
        "field": "email",
        "message": "Invalid email format"
      }
    ]
  }
}
```

## 状态码

| 状态码 | 含义 | 使用场景 |
|--------|------|----------|
| 200 | OK | 成功 |
| 201 | Created | 资源创建成功 |
| 204 | No Content | 删除成功 |
| 400 | Bad Request | 参数错误 |
| 401 | Unauthorized | 未认证 |
| 403 | Forbidden | 无权限 |
| 404 | Not Found | 资源不存在 |
| 409 | Conflict | 资源冲突 |
| 422 | Unprocessable Entity | 验证失败 |
| 500 | Internal Server Error | 服务器错误 |

## 版本管理

```
# URL 版本（推荐）
/api/v1/users
/api/v2/users

# Header 版本
Accept: application/vnd.company.v1+json
```