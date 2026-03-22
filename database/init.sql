# Database initialization script

CREATE DATABASE IF NOT EXISTS aicompany
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE aicompany;

-- 任务表
CREATE TABLE IF NOT EXISTS tasks (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    type ENUM('feature', 'bugfix', 'refactor', 'docs') NOT NULL,
    status ENUM('pending', 'in_progress', 'review', 'done', 'blocked') DEFAULT 'pending',
    priority ENUM('low', 'medium', 'high', 'critical') DEFAULT 'medium',
    assigned_agent VARCHAR(50),
    github_issue_id BIGINT,
    github_project_id BIGINT,
    parent_task_id BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    INDEX idx_status (status),
    INDEX idx_agent (assigned_agent),
    INDEX idx_github_issue (github_issue_id),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Agent 状态表
CREATE TABLE IF NOT EXISTS agent_status (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    agent_name VARCHAR(50) NOT NULL UNIQUE,
    status ENUM('idle', 'working', 'error', 'offline') DEFAULT 'offline',
    current_task_id BIGINT,
    last_heartbeat TIMESTAMP NULL,
    total_tasks_completed INT DEFAULT 0,
    config JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 任务活动日志
CREATE TABLE IF NOT EXISTS task_activities (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    task_id BIGINT NOT NULL,
    agent_name VARCHAR(50) NOT NULL,
    action VARCHAR(100) NOT NULL,
    details JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_task (task_id),
    INDEX idx_agent (agent_name),
    INDEX idx_created (created_at),
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 需求表
CREATE TABLE IF NOT EXISTS requirements (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    source ENUM('dashboard', 'github', 'api') DEFAULT 'dashboard',
    github_issue_id BIGINT,
    status ENUM('new', 'analyzing', 'planned', 'in_progress', 'done') DEFAULT 'new',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_status (status),
    INDEX idx_source (source)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Agent 工作上下文（共享记忆）
CREATE TABLE IF NOT EXISTS agent_context (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    agent_name VARCHAR(50) NOT NULL,
    context_type VARCHAR(50) NOT NULL,
    content JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_agent_type (agent_name, context_type),
    INDEX idx_agent (agent_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 工作流状态表
CREATE TABLE IF NOT EXISTS workflow_states (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    requirement_id BIGINT NOT NULL,
    current_stage ENUM('analysis', 'backend', 'frontend', 'testing', 'review', 'completed') NOT NULL,
    stage_status JSON,  -- 各阶段状态详情
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (requirement_id) REFERENCES requirements(id) ON DELETE CASCADE,
    INDEX idx_requirement (requirement_id),
    INDEX idx_stage (current_stage)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 插入初始 Agent 状态
INSERT INTO agent_status (agent_name, status, config) VALUES
    ('architect', 'offline', '{"model": "anthropic/claude-sonnet-4-6", "port": 8001}'),
    ('backend', 'offline', '{"model": "anthropic/claude-sonnet-4-6", "port": 8002}'),
    ('frontend', 'offline', '{"model": "anthropic/claude-sonnet-4-6", "port": 8003}'),
    ('tester', 'offline', '{"model": "anthropic/claude-haiku-4-5", "port": 8004}')
ON DUPLICATE KEY UPDATE status = 'offline';