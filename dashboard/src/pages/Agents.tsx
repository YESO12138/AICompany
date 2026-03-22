import { useQuery } from '@tanstack/react-query'
import EmployeeAvatar from '../components/EmployeeAvatar'

interface AgentInfo {
  status: string
  endpoint: string
  error?: string
  last_heartbeat?: string
}

interface AgentsResponse {
  agents: Record<string, AgentInfo>
}

const agentDescriptions: Record<string, string> = {
  architect: '负责系统架构设计、API 设计、技术选型',
  backend: '负责 API 实现、数据库设计、业务逻辑',
  frontend: '负责 UI 组件开发、页面实现、交互设计',
  tester: '负责测试用例设计、自动化测试、质量保证',
}

const agentNames: Record<string, string> = {
  architect: '架构师',
  backend: '后端开发',
  frontend: '前端开发',
  tester: '测试工程师',
}

export default function Agents() {
  const { data, isLoading } = useQuery<AgentsResponse>({
    queryKey: ['agents'],
    queryFn: async () => {
      const res = await fetch('/api/v1/agents')
      if (!res.ok) throw new Error('Failed to fetch')
      return res.json()
    },
    refetchInterval: 3000,
  })

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-slate-200 rounded w-1/4" />
          <div className="grid grid-cols-2 gap-6">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-64 bg-slate-200 rounded-xl" />
            ))}
          </div>
        </div>
      </div>
    )
  }

  const agents = data?.agents ? Object.entries(data.agents).map(([name, info]) => ({
    name,
    ...info
  })) : []

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-slate-900">团队成员</h1>
        <p className="text-slate-500 mt-1">各成员运行状态和详情</p>
      </div>

      <div className="grid grid-cols-2 gap-6">
        {agents.map((agent) => {
          // 根据状态判断显示模式
          let displayStatus: 'idle' | 'busy' | 'offline' | 'online' = 'online'
          if (agent.status === 'offline' || agent.status === 'error') {
            displayStatus = 'offline'
          } else if (agent.status === 'busy' || agent.status === 'working') {
            displayStatus = 'busy'
          } else if (agent.status === 'idle') {
            displayStatus = 'idle'
          } else if (agent.status === 'online') {
            displayStatus = 'idle'
          }

          return (
            <div
              key={agent.name}
              className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 overflow-hidden"
            >
              <div className="flex items-start gap-6">
                {/* 员工形象 */}
                <div className="flex-shrink-0">
                  <EmployeeAvatar
                    name={agent.name}
                    status={displayStatus}
                    role={agentNames[agent.name] || agent.name}
                  />
                </div>

                {/* 详细信息 */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2">
                    <h3 className="text-lg font-semibold text-slate-900">
                      {agentNames[agent.name] || agent.name}
                    </h3>
                  </div>
                  <p className="text-sm text-slate-500 mb-4">
                    {agentDescriptions[agent.name]}
                  </p>

                  <div className="space-y-3 text-sm">
                    <div className="flex items-center gap-2">
                      <span className="text-slate-400 w-16">端点</span>
                      <code className="px-2 py-1 bg-slate-100 rounded text-slate-700 text-xs truncate">
                        {agent.endpoint}
                      </code>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-slate-400 w-16">状态</span>
                      <span className={`px-2 py-1 rounded text-xs ${
                        displayStatus === 'idle' ? 'bg-green-100 text-green-700' :
                        displayStatus === 'busy' ? 'bg-yellow-100 text-yellow-700' :
                        displayStatus === 'offline' ? 'bg-red-100 text-red-700' :
                        'bg-blue-100 text-blue-700'
                      }`}>
                        {displayStatus === 'idle' ? '☕ 空闲休息中' :
                         displayStatus === 'busy' ? '⌨️ 努力工作中' :
                         displayStatus === 'offline' ? '😵 离线' :
                         '✨ 准备就绪'}
                      </span>
                    </div>
                    {agent.error && (
                      <div className="flex items-start gap-2">
                        <span className="text-slate-400 w-16">错误</span>
                        <span className="text-red-500 text-xs">{agent.error}</span>
                      </div>
                    )}
                    {agent.last_heartbeat && (
                      <div className="flex items-center gap-2">
                        <span className="text-slate-400 w-16">心跳</span>
                        <span className="text-slate-500 text-xs">
                          {new Date(agent.last_heartbeat).toLocaleString('zh-CN')}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}