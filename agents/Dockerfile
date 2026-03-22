# AI Company Agent Dockerfile
ARG AGENT_ROLE=architect

FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# 复制 Agent 配置
COPY agents/${AGENT_ROLE}/ /app/agent/
COPY shared/ /app/shared/

# 复制启动脚本
COPY scripts/agent-entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# 创建工作目录
RUN mkdir -p /app/workspace/memory

# 设置环境变量
ARG AGENT_ROLE
ENV AGENT_ROLE=${AGENT_ROLE}
ENV PYTHONUNBUFFERED=1

EXPOSE ${AGENT_PORT:-8001}

ENTRYPOINT ["/app/entrypoint.sh"]