---
description: "MySQL 性能优化和最佳实践"
nanobot:
  always: true
---

# MySQL Patterns

## 查询优化

### 索引策略
```sql
-- 主键索引
CREATE TABLE users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) NOT NULL
);

-- 唯一索引
CREATE UNIQUE INDEX idx_users_email ON users(email);

-- 复合索引（遵循最左前缀）
CREATE INDEX idx_orders_user_status ON orders(user_id, status);

-- 全文索引
CREATE FULLTEXT INDEX idx_articles_content ON articles(content);
```

### 查询优化
```sql
-- ❌ 避免 SELECT *
SELECT * FROM users;

-- ✅ 明确指定字段
SELECT id, name, email FROM users;

-- ❌ 避免 N+1 问题
-- 使用 JOIN 或 IN 查询
SELECT o.*, u.name
FROM orders o
JOIN users u ON o.user_id = u.id
WHERE o.status = 'pending';

-- ✅ 使用覆盖索引
CREATE INDEX idx_users_status_name ON users(status, name);
SELECT name FROM users WHERE status = 'active';  -- 覆盖索引
```

### 分页优化
```sql
-- ❌ 大偏移量分页
SELECT * FROM users LIMIT 10000, 20;

-- ✅ 使用游标分页
SELECT * FROM users
WHERE id > 10000
ORDER BY id
LIMIT 20;
```

## 表设计

### 数据类型选择
| 数据类型 | 使用场景 |
|----------|----------|
| TINYINT | 布尔值、状态码 |
| INT | 主键（数据量小） |
| BIGINT | 主键（数据量大） |
| VARCHAR | 短文本 |
| TEXT | 长文本 |
| DATETIME | 时间戳 |
| JSON | 灵活结构 |

### 字符集和排序
```sql
-- 推荐：utf8mb4 支持表情符号
CREATE TABLE users (
    id BIGINT PRIMARY KEY,
    name VARCHAR(100)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 性能监控

### 慢查询分析
```sql
-- 查看慢查询配置
SHOW VARIABLES LIKE 'slow_query%';

-- 分析执行计划
EXPLAIN ANALYZE SELECT ...;

-- 查看索引使用情况
SHOW INDEX FROM users;
```

### 常见问题排查
```sql
-- 查看当前连接
SHOW PROCESSLIST;

-- 查看 InnoDB 状态
SHOW ENGINE INNODB STATUS;

-- 查看表状态
SHOW TABLE STATUS LIKE 'users';
```