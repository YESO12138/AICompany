#!/bin/bash
# 停止所有服务

echo "🛑 停止所有服务..."

# 停止 Python 进程
pkill -f "app.gateway.main" 2>/dev/null || true
pkill -f "app.orchestrator.main" 2>/dev/null || true
pkill -f "app.agent.architect" 2>/dev/null || true
pkill -f "app.agent.backend" 2>/dev/null || true
pkill -f "app.agent.frontend" 2>/dev/null || true
pkill -f "app.agent.tester" 2>/dev/null || true

# 停止 Dashboard
pkill -f "vite" 2>/dev/null || true

echo "✅ 所有服务已停止"