---
description: "Python 最佳实践和设计模式"
nanobot:
  always: true
---

# Python Patterns

## 代码风格

### 命名约定
```python
# 变量和函数：snake_case
user_name = "John"
def get_user_by_id(user_id: int) -> User:
    pass

# 类：PascalCase
class UserService:
    pass

# 常量：UPPER_SNAKE_CASE
MAX_RETRY_COUNT = 3
DEFAULT_TIMEOUT = 30

# 私有属性：_前缀
def _internal_helper():
    pass
```

### 类型注解
```python
from typing import Optional, List, Dict, Any

def process_data(
    items: List[Dict[str, Any]],
    threshold: float = 0.5,
) -> Optional[Dict[str, Any]]:
    """处理数据，返回结果或None"""
    pass
```

## 常用模式

### 依赖注入
```python
class UserService:
    def __init__(self, db: Database, cache: Cache):
        self.db = db
        self.cache = cache

# 使用
service = UserService(db=mysql_db, cache=redis_cache)
```

### 工厂模式
```python
class ServiceFactory:
    @staticmethod
    def create_user_service() -> UserService:
        return UserService(
            db=get_database(),
            cache=get_cache()
        )
```

### 仓储模式
```python
class UserRepository:
    def __init__(self, db: Database):
        self.db = db

    async def find_by_id(self, user_id: int) -> Optional[User]:
        async with self.db.session() as session:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            return result.scalar_one_or_none()
```

## 错误处理

### 自定义异常
```python
class AppError(Exception):
    """应用基础异常"""
    def __init__(self, message: str, code: str):
        self.message = message
        self.code = code
        super().__init__(message)

class NotFoundError(AppError):
    def __init__(self, resource: str, resource_id: int):
        super().__init__(
            message=f"{resource} not found: {resource_id}",
            code="NOT_FOUND"
        )
```

### 错误处理装饰器
```python
def handle_errors(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except AppError:
            raise
        except Exception as e:
            logger.exception("Unexpected error")
            raise AppError(
                message="Internal server error",
                code="INTERNAL_ERROR"
            )
    return wrapper
```

## 异步模式

### 异步上下文管理
```python
class Database:
    async def __aenter__(self):
        self.session = await self.create_session()
        return self.session

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

# 使用
async with Database() as db:
    await db.execute(...)
```

### 异步生成器
```python
async def get_users_batch(batch_size: int = 100):
    offset = 0
    while True:
        users = await db.fetch_users(offset, batch_size)
        if not users:
            break
        yield users
        offset += batch_size
```