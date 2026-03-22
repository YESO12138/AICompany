#!/bin/bash
set -e

# Agent entrypoint script
ROLE=${AGENT_ROLE:-architect}
PORT=${AGENT_PORT:-8001}

echo "Starting ${ROLE} agent on port ${PORT}..."

# 初始化工作目录
mkdir -p /app/workspace/memory

# 启动 Agent
exec python -m orchestrator.agent --role "${ROLE}" --port "${PORT}"