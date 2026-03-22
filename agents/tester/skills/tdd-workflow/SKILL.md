---
description: "测试驱动开发工作流程"
nanobot:
  always: true
---

# TDD Workflow

## TDD 核心循环

### Red-Green-Refactor
```
┌─────────────────────────────────────────┐
│                                         │
│   1. RED: 写一个失败的测试              │
│      ↓                                  │
│   2. GREEN: 写最少的代码让测试通过      │
│      ↓                                  │
│   3. REFACTOR: 重构代码                 │
│      ↓                                  │
│   重复...                               │
│                                         │
└─────────────────────────────────────────┘
```

### TDD 规则
1. **规则一**：只有当测试失败时才写生产代码
2. **规则二**：只写刚好能让测试失败的程度
3. **规则三**：只写刚好能让测试通过的代码

## TDD 实践流程

### 1. 需求分析
```
需求：用户登录功能

验收条件：
- 用户可以用邮箱和密码登录
- 登录成功跳转到首页
- 登录失败显示错误信息
- 密码错误3次锁定账户
```

### 2. 编写测试（RED）
```python
# tests/test_auth.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class TestUserLogin:
    """用户登录测试"""

    def test_login_success(self):
        """测试登录成功"""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "correct_password"
            }
        )
        assert response.status_code == 200
        assert "access_token" in response.json()

    def test_login_wrong_password(self):
        """测试密码错误"""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "wrong_password"
            }
        )
        assert response.status_code == 401
        assert response.json()["error"] == "密码错误"

    def test_login_user_not_found(self):
        """测试用户不存在"""
        response = client.post(
            "/api/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "any_password"
            }
        )
        assert response.status_code == 401
        assert response.json()["error"] == "用户不存在"

    def test_login_locked_account(self):
        """测试账户锁定"""
        # 连续失败3次
        for _ in range(3):
            client.post(
                "/api/auth/login",
                json={
                    "email": "locked@example.com",
                    "password": "wrong_password"
                }
            )

        # 第4次尝试
        response = client.post(
            "/api/auth/login",
            json={
                "email": "locked@example.com",
                "password": "correct_password"
            }
        )
        assert response.status_code == 403
        assert "锁定" in response.json()["error"]
```

### 3. 实现代码（GREEN）
```python
# app/api/auth.py
from fastapi import APIRouter, HTTPException
from app.services.auth import AuthService

router = APIRouter()
auth_service = AuthService()

@router.post("/login")
async def login(credentials: LoginRequest):
    # 检查账户锁定
    if await auth_service.is_locked(credentials.email):
        raise HTTPException(
            status_code=403,
            detail="账户已被锁定"
        )

    # 验证用户
    user = await auth_service.authenticate(
        credentials.email,
        credentials.password
    )

    if not user:
        # 记录失败次数
        await auth_service.record_failure(credentials.email)

        if await auth_service.should_lock(credentials.email):
            raise HTTPException(
                status_code=403,
                detail="账户已被锁定"
            )

        raise HTTPException(
            status_code=401,
            detail="邮箱或密码错误"
        )

    # 重置失败计数
    await auth_service.reset_failures(credentials.email)

    return {
        "access_token": auth_service.create_token(user)
    }
```

### 4. 重构（REFACTOR）
```python
# 重构后
@router.post("/login")
async def login(credentials: LoginRequest):
    email = credentials.email

    if await auth_service.is_locked(email):
        raise AccountLockedError(email)

    user = await auth_service.authenticate(email, credentials.password)

    if not user:
        await auth_service.record_failure(email)

        if await auth_service.should_lock(email):
            raise AccountLockedError(email)

        raise InvalidCredentialsError()

    await auth_service.reset_failures(email)

    return LoginResponse(
        access_token=auth_service.create_token(user)
    )
```

## 测试分类

### 单元测试
```python
# 测试单个函数
def test_password_hash():
    """测试密码哈希"""
    password = "test_password"
    hashed = hash_password(password)

    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)

# 测试单个类方法
def test_user_service_create():
    """测试用户创建"""
    service = UserService(mock_db)
    user = service.create(email="test@example.com")

    assert user.email == "test@example.com"
```

### 集成测试
```python
# 测试 API 和数据库
@pytest.mark.asyncio
async def test_create_user_flow():
    """测试完整用户创建流程"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # 创建用户
        response = await client.post(
            "/api/users",
            json={"email": "new@example.com", "name": "New User"}
        )
        assert response.status_code == 201

        user_id = response.json()["id"]

        # 验证用户存在
        response = await client.get(f"/api/users/{user_id}")
        assert response.status_code == 200
        assert response.json()["email"] == "new@example.com"
```

### E2E 测试
```python
# tests/e2e/test_user_journey.py
def test_user_registration_to_purchase():
    """测试从注册到购买的完整流程"""
    # 1. 注册
    register_and_login()

    # 2. 浏览商品
    browse_products()

    # 3. 添加购物车
    add_to_cart()

    # 4. 结算
    checkout()

    # 5. 支付
    complete_payment()
```

## 测试覆盖率

### 配置
```ini
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = --cov=app --cov-report=html --cov-report=term-missing
```

### 运行
```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_auth.py::TestUserLogin::test_login_success

# 生成覆盖率报告
pytest --cov=app --cov-report=html

# 只运行失败的测试
pytest --lf

# 并行运行
pytest -n auto
```

## Mock 和 Fixture

### Fixture
```python
# conftest.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_db():
    return MockDatabase()

@pytest.fixture
def authenticated_client(client):
    # 先登录
    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "password"}
    )
    token = response.json()["access_token"]

    # 添加认证头
    client.headers["Authorization"] = f"Bearer {token}"
    return client
```

### Mock
```python
from unittest.mock import Mock, patch

def test_send_email():
    """测试发送邮件（Mock SMTP）"""
    with patch("smtplib.SMTP") as mock_smtp:
        # 配置 Mock
        mock_instance = Mock()
        mock_smtp.return_value.__enter__.return_value = mock_instance

        # 调用函数
        send_email("to@example.com", "Subject", "Body")

        # 验证调用
        mock_instance.send_message.assert_called_once()
```

## 持续集成

### GitHub Actions
```yaml
name: Tests

on: [push, pull_request]

jobs:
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

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run tests
        run: pytest --cov=app --cov-fail-under=80
```