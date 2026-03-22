#!/bin/bash
# 开发环境启动脚本

set -e

echo "🚀 启动 AI Company 开发环境..."

# 检查 .env 文件
if [ ! -f "config/.env" ]; then
    echo "⚠️  请先复制 config/.env.example 到 config/.env 并填写配置"
    echo "   cp config/.env.example config/.env"
    exit 1
fi

# 加载环境变量
export $(grep -v '^#' config/.env | xargs)

# 启动 MySQL 和 Redis（如果使用 Docker）
echo "📦 检查 Docker 服务..."
if command -v docker &> /dev/null; then
    docker-compose up -d mysql redis
    echo "✅ MySQL 和 Redis 已启动"
fi

# 等待服务就绪
echo "⏳ 等待服务就绪..."
sleep 5

# 启动各个服务
echo ""
echo "启动服务..."

# 启动 Gateway
echo "🌐 启动 API Gateway (端口 8000)..."
python -m app.gateway.main &
GATEWAY_PID=$!

# 启动 Orchestrator
echo "🎯 启动 Orchestrator (端口 9000)..."
python -m app.orchestrator.main &
ORCHESTRATOR_PID=$!

# 启动 Architect Agent
echo "🏗️  启动 Architect Agent (端口 8001)..."
python -m app.agent.architect &
ARCHITECT_PID=$!

# 启动 Backend Agent
echo "⚙️  启动 Backend Agent (端口 8002)..."
python -m app.agent.backend &
BACKEND_PID=$!

# 启动 Frontend Agent
echo "🎨 启动 Frontend Agent (端口 8003)..."
python -m app.agent.frontend &
FRONTEND_PID=$!

# 启动 Tester Agent
echo "🧪 启动 Tester Agent (端口 8004)..."
python -m app.agent.tester &
TESTER_PID=$!

# 启动 Dashboard
echo "📊 启动 Dashboard (端口 3000)..."
cd dashboard && npm run dev &
DASHBOARD_PID=$!
cd ..

echo ""
echo "✅ 所有服务已启动!"
echo ""
echo "📍 服务地址:"
echo "   Dashboard:    http://localhost:3000"
echo "   API Gateway:  http://localhost:8000"
echo "   API Docs:     http://localhost:8000/docs"
echo ""
echo "📍 Agent 端点:"
echo "   Architect:    http://localhost:8001"
echo "   Backend:      http://localhost:8002"
echo "   Frontend:     http://localhost:8003"
echo "   Tester:       http://localhost:8004"
echo ""
echo "按 Ctrl+C 停止所有服务"

# 等待任意进程退出
trap "kill $GATEWAY_PID $ORCHESTRATOR_PID $ARCHITECT_PID $BACKEND_PID $FRONTEND_PID $TESTER_PID $DASHBOARD_PID 2>/dev/null" EXIT
wait