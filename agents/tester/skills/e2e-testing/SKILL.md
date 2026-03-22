---
description: "E2E 测试最佳实践和 Playwright 模式"
nanobot:
  always: true
---

# E2E Testing

## 测试策略

### 测试金字塔
```
        /\
       /E2E\        10% - 关键用户流程
      /------\
     / 集成测试 \     20% - API、数据库
    /----------\
   /   单元测试  \   70% - 函数、组件
  /--------------\
```

### 选择测试场景
| 场景 | 适合 E2E |
|------|----------|
| 用户登录/注册 | ✅ |
| 核心业务流程 | ✅ |
| 支付流程 | ✅ |
| 表单验证 | ❌ 单元测试 |
| 组件渲染 | ❌ 单元测试 |

## Playwright 基础

### 配置文件
```typescript
// playwright.config.ts
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
});
```

### 基础测试
```typescript
import { test, expect } from '@playwright/test';

test.describe('用户登录', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
  });

  test('成功登录', async ({ page }) => {
    // 填写表单
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');

    // 提交
    await page.click('button[type="submit"]');

    // 验证跳转
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('.welcome-message')).toBeVisible();
  });

  test('登录失败显示错误', async ({ page }) => {
    await page.fill('[name="email"]', 'wrong@example.com');
    await page.fill('[name="password"]', 'wrongpassword');
    await page.click('button[type="submit"]');

    await expect(page.locator('.error-message')).toContainText('邮箱或密码错误');
  });
});
```

## 页面对象模式

### Page Object 定义
```typescript
// pages/LoginPage.ts
import { Page, Locator } from '@playwright/test';

export class LoginPage {
  readonly page: Page;
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly submitButton: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    this.page = page;
    this.emailInput = page.locator('[name="email"]');
    this.passwordInput = page.locator('[name="password"]');
    this.submitButton = page.locator('button[type="submit"]');
    this.errorMessage = page.locator('.error-message');
  }

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }
}
```

### 使用 Page Object
```typescript
// tests/auth.spec.ts
import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/LoginPage';

test.describe('登录流程', () => {
  let loginPage: LoginPage;

  test.beforeEach(async ({ page }) => {
    loginPage = new LoginPage(page);
    await loginPage.goto();
  });

  test('成功登录', async ({ page }) => {
    await loginPage.login('test@example.com', 'password123');

    await expect(page).toHaveURL('/dashboard');
  });
});
```

## 高级技巧

### 等待策略
```typescript
// 等待元素出现
await page.waitForSelector('.loaded');

// 等待网络请求完成
await page.waitForLoadState('networkidle');

// 等待特定请求
const responsePromise = page.waitForResponse('**/api/users');
await page.click('button.fetch-users');
const response = await responsePromise;

// 等待 URL 变化
await page.waitForURL('**/dashboard');

// 自定义等待
await page.waitForFunction(() => {
  return document.querySelector('.status')?.textContent === '完成';
});
```

### 模拟 API
```typescript
test('模拟 API 响应', async ({ page }) => {
  // 模拟成功响应
  await page.route('**/api/users', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        { id: 1, name: 'Test User' },
      ]),
    });
  });

  // 模拟错误
  await page.route('**/api/error', async (route) => {
    await route.fulfill({
      status: 500,
      body: 'Server Error',
    });
  });

  await page.goto('/users');
});
```

### 测试文件上传
```typescript
test('上传文件', async ({ page }) => {
  // 使用 setInputFiles
  await page.setInputFiles('input[type="file"]', {
    name: 'test.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('test content'),
  });

  // 或者上传真实文件
  await page.setInputFiles('input[type="file"]', 'path/to/file.pdf');
});
```

### 测试多标签页
```typescript
test('新标签页', async ({ page, context }) => {
  // 监听新页面
  const pagePromise = context.waitForEvent('page');

  // 触发打开新标签
  await page.click('a[target="_blank"]');

  // 获取新页面
  const newPage = await pagePromise;
  await newPage.waitForLoadState();

  // 在新页面操作
  await expect(newPage).toHaveURL(/external/);
});
```

## 测试数据管理

### 测试夹具
```typescript
// fixtures/auth.ts
import { test as base } from '@playwright/test';

type AuthFixtures = {
  authenticatedPage: Page;
};

export const test = base.extend<AuthFixtures>({
  authenticatedPage: async ({ page }, use) => {
    // 登录
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');

    // 使用已认证的页面
    await use(page);
  },
});

// 使用
test('需要登录的测试', async ({ authenticatedPage }) => {
  await authenticatedPage.goto('/profile');
  // 已经是登录状态
});
```

### 数据库清理
```typescript
// setup/cleanup.ts
import { test as base } from '@playwright/test';

export const test = base.extend({
  page: async ({ page }, use) => {
    // 测试前
    await page.goto('/');
    await page.evaluate(() => {
      localStorage.clear();
      sessionStorage.clear();
    });

    await use(page);

    // 测试后清理
    await page.evaluate(() => {
      indexedDB.deleteDatabase('appDB');
    });
  },
});
```

## CI/CD 集成

### GitHub Actions
```yaml
name: E2E Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright browsers
        run: npx playwright install --with-deps

      - name: Run tests
        run: npx playwright test

      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: playwright-report/
          retention-days: 30
```