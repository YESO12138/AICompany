import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

interface WorkReport {
  agent: string
  task_id?: string
  task_title?: string
  summary?: string
  timestamp?: string
}

interface Activity {
  type: string
  task_id?: string
  title?: string
  agent?: string
  status?: string
  requirement_id?: string
  timestamp: string
}

interface RuntimeLog {
  agent: string
  level: string
  message: string
  timestamp: string
  module?: string
  funcName?: string
  lineno?: number
}

const agentConfig = {
  architect: { icon: '👔', label: '架构师', color: 'purple' },
  backend: { icon: '⚙️', label: '后端开发', color: 'green' },
  frontend: { icon: '🎨', label: '前端开发', color: 'yellow' },
  tester: { icon: '🧪', label: '测试工程师', color: 'red' },
}

const activityTypeLabels: Record<string, string> = {
  task_created: '📝 创建任务',
  task_claimed: '🎯 领取任务',
  task_submitted: '📤 提交任务',
  task_testing: '🧪 开始测试',
  task_completed: '✅ 完成任务',
  task_tested: '🎯 测试完成',
  task_updated: '🔄 更新任务',
  requirement_submitted: '📢 提交需求',
  requirement_analyzed: '🔍 需求分析完成',
  requirement_completed: '🎉 需求完成',
  agent_working: '⌨️ 工作中',
  work_report: '📋 工作简报',
  signal_emitted: '📡 发送信号',
}

export default function Logs() {
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'reports' | 'activities' | 'runtime'>('runtime')

  const { data: reports, isLoading: reportsLoading } = useQuery<{ reports: WorkReport[] }>({
    queryKey: ['work-reports'],
    queryFn: async () => {
      const res = await fetch('/api/v1/work-reports?limit=50')
      if (!res.ok) return { reports: [] }
      return res.json()
    },
    refetchInterval: 5000,
  })

  const { data: activities, isLoading: activitiesLoading } = useQuery<{ activities: Activity[] }>({
    queryKey: ['activities'],
    queryFn: async () => {
      const res = await fetch('/api/v1/dashboard/activities?limit=100')
      if (!res.ok) return { activities: [] }
      return res.json()
    },
    refetchInterval: 5000,
  })

  const { data: runtimeLogs, isLoading: logsLoading } = useQuery<{ logs: RuntimeLog[] }>({
    queryKey: ['runtime-logs', selectedAgent],
    queryFn: async () => {
      const url = selectedAgent
        ? `/api/v1/logs/${selectedAgent}?limit=200`
        : '/api/v1/logs?limit=200'
      const res = await fetch(url)
      if (!res.ok) return { logs: [] }
      return res.json()
    },
    refetchInterval: 3000,
  })

  const isLoading = reportsLoading || activitiesLoading || logsLoading

  // Filter by selected agent
  const filteredReports = selectedAgent
    ? reports?.reports?.filter((r) => r.agent === selectedAgent)
    : reports?.reports

  const filteredActivities = selectedAgent
    ? activities?.activities?.filter((a) => a.agent === selectedAgent)
    : activities?.activities

  // Group activities by time
  const groupByTime = (items: { timestamp?: string }[]) => {
    const groups: { [key: string]: { timestamp?: string }[] } = {}
    items?.forEach((item) => {
      const date = new Date(item.timestamp || '')
      const key = date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
      if (!groups[key]) groups[key] = []
      groups[key].push(item)
    })
    return groups
  }

  const reportGroups = groupByTime(filteredReports || [])
  const activityGroups = groupByTime(filteredActivities || [])

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">工作日志</h1>
        <p className="text-slate-500 mt-1">查看各 Agent 的工作记录、系统活动和运行日志</p>
      </div>

      {/* Agent Filter */}
      <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
        <button
          onClick={() => setSelectedAgent(null)}
          className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition ${
            selectedAgent === null
              ? 'bg-slate-900 text-white'
              : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
          }`}
        >
          全部
        </button>
        {Object.entries(agentConfig).map(([key, config]) => (
          <button
            key={key}
            onClick={() => setSelectedAgent(key)}
            className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition flex items-center gap-2 ${
              selectedAgent === key
                ? 'bg-slate-900 text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <span>{config.icon}</span>
            <span>{config.label}</span>
          </button>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-slate-100 p-1 rounded-lg w-fit">
        <button
          onClick={() => setActiveTab('runtime')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition ${
            activeTab === 'runtime'
              ? 'bg-white text-slate-900 shadow-sm'
              : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          🖥️ 运行日志
        </button>
        <button
          onClick={() => setActiveTab('reports')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition ${
            activeTab === 'reports'
              ? 'bg-white text-slate-900 shadow-sm'
              : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          📋 工作简报
        </button>
        <button
          onClick={() => setActiveTab('activities')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition ${
            activeTab === 'activities'
              ? 'bg-white text-slate-900 shadow-sm'
              : 'text-slate-500 hover:text-slate-700'
          }`}
        >
          📊 系统活动
        </button>
      </div>

      {/* Content */}
      <AnimatePresence mode="wait">
        {isLoading ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="animate-pulse bg-slate-100 rounded-xl h-24" />
            ))}
          </div>
        ) : activeTab === 'runtime' ? (
          <motion.div
            key="runtime"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="bg-slate-900 rounded-xl p-4 font-mono text-sm overflow-auto max-h-[600px]"
          >
            {runtimeLogs?.logs && runtimeLogs.logs.length > 0 ? (
              <div className="space-y-1">
                {runtimeLogs.logs.map((log, i) => {
                  const config = agentConfig[log.agent as keyof typeof agentConfig]
                  return (
                    <div
                      key={i}
                      className="flex gap-2 py-1 hover:bg-slate-800 px-2 rounded"
                    >
                      <span className="text-slate-500 shrink-0">
                        {new Date(log.timestamp).toLocaleTimeString('zh-CN', {
                          hour: '2-digit',
                          minute: '2-digit',
                          second: '2-digit'
                        })}
                      </span>
                      <span className={`shrink-0 w-16 ${
                        log.level === 'DEBUG' ? 'text-slate-400' :
                        log.level === 'INFO' ? 'text-blue-400' :
                        log.level === 'WARNING' ? 'text-yellow-400' :
                        log.level === 'ERROR' ? 'text-red-400' :
                        'text-red-500'
                      }`}>
                        [{log.level}]
                      </span>
                      <span className="text-purple-400 shrink-0 w-20">
                        [{config?.icon || '👤'} {log.agent}]
                      </span>
                      <span className="text-slate-300 flex-1">
                        {log.message}
                      </span>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="text-center py-12 text-slate-500">
                <div className="text-4xl mb-2">📭</div>
                <p>暂无运行日志</p>
                <p className="text-xs mt-2">Agent 启动后将在此显示日志</p>
              </div>
            )}
          </motion.div>
        ) : activeTab === 'reports' ? (
          <motion.div
            key="reports"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="space-y-6"
          >
            {Object.entries(reportGroups).map(([date, items]) => (
              <div key={date}>
                <h3 className="text-sm font-medium text-slate-400 mb-3 sticky top-0 bg-slate-50 py-1">
                  {date}
                </h3>
                <div className="space-y-3">
                  {items.map((report, i) => {
                    const r = report as WorkReport
                    const config = agentConfig[r.agent as keyof typeof agentConfig]
                    return (
                      <motion.div
                        key={i}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.05 }}
                        className={`bg-white rounded-xl p-4 border-l-4 shadow-sm ${
                          config?.color === 'purple' ? 'border-purple-500' :
                          config?.color === 'green' ? 'border-green-500' :
                          config?.color === 'yellow' ? 'border-yellow-500' :
                          'border-red-500'
                        }`}
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <span className="text-lg">{config?.icon || '👤'}</span>
                            <span className="font-medium text-slate-900">
                              {config?.label || r.agent}
                            </span>
                          </div>
                          <span className="text-xs text-slate-400">
                            {r.timestamp ? new Date(r.timestamp).toLocaleTimeString('zh-CN', {
                              hour: '2-digit',
                              minute: '2-digit',
                              second: '2-digit'
                            }) : ''}
                          </span>
                        </div>
                        {r.task_title && (
                          <div className="text-sm text-slate-500 mb-2 flex items-center gap-2">
                            <span className="text-slate-400">📋</span>
                            <span className="truncate">{r.task_title}</span>
                          </div>
                        )}
                        <p className="text-sm text-slate-700 bg-slate-50 rounded-lg p-3">
                          {r.summary || '无摘要'}
                        </p>
                        {r.task_id && (
                          <div className="mt-2 text-xs text-slate-400">
                            Task ID: {r.task_id.slice(0, 8)}...
                          </div>
                        )}
                      </motion.div>
                    )
                  })}
                </div>
              </div>
            ))}
            {(!filteredReports || filteredReports.length === 0) && (
              <div className="text-center py-12 text-slate-400">
                <div className="text-4xl mb-2">📭</div>
                <p>暂无工作简报</p>
              </div>
            )}
          </motion.div>
        ) : (
          <motion.div
            key="activities"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="space-y-6"
          >
            {Object.entries(activityGroups).map(([date, items]) => (
              <div key={date}>
                <h3 className="text-sm font-medium text-slate-400 mb-3 sticky top-0 bg-slate-50 py-1">
                  {date}
                </h3>
                <div className="relative">
                  {/* Timeline line */}
                  <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-slate-200" />

                  <div className="space-y-2">
                    {items.map((activity, i) => {
                      const a = activity as Activity
                      const config = a.agent ? agentConfig[a.agent as keyof typeof agentConfig] : null
                      const typeLabel = activityTypeLabels[a.type] || a.type

                      return (
                        <motion.div
                          key={i}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: i * 0.03 }}
                          className="relative pl-10"
                        >
                          {/* Timeline dot */}
                          <div className={`absolute left-2 top-4 w-4 h-4 rounded-full border-2 border-white ${
                            config?.color === 'purple' ? 'bg-purple-500' :
                            config?.color === 'green' ? 'bg-green-500' :
                            config?.color === 'yellow' ? 'bg-yellow-500' :
                            config?.color === 'red' ? 'bg-red-500' :
                            'bg-slate-400'
                          }`} />

                          <div className="bg-white rounded-lg p-3 shadow-sm border border-slate-100">
                            <div className="flex items-center justify-between mb-1">
                              <div className="flex items-center gap-2">
                                <span className="text-sm font-medium text-slate-700">
                                  {typeLabel}
                                </span>
                                {config && (
                                  <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-500">
                                    {config.icon} {config.label}
                                  </span>
                                )}
                              </div>
                              <span className="text-xs text-slate-400">
                                {new Date(a.timestamp).toLocaleTimeString('zh-CN', {
                                  hour: '2-digit',
                                  minute: '2-digit',
                                  second: '2-digit'
                                })}
                              </span>
                            </div>
                            {(a.title || a.task_id) && (
                              <div className="text-sm text-slate-500">
                                {a.title && <span>{a.title}</span>}
                                {a.task_id && (
                                  <span className="text-xs text-slate-400 ml-2">
                                    ({a.task_id.slice(0, 8)}...)
                                  </span>
                                )}
                              </div>
                            )}
                            {a.status && (
                              <span className={`inline-block mt-1 text-xs px-2 py-0.5 rounded ${
                                a.status === 'completed' || a.status === 'passed' ? 'bg-green-100 text-green-700' :
                                a.status === 'failed' ? 'bg-red-100 text-red-700' :
                                a.status === 'pending' ? 'bg-yellow-100 text-yellow-700' :
                                'bg-slate-100 text-slate-600'
                              }`}>
                                {a.status}
                              </span>
                            )}
                          </div>
                        </motion.div>
                      )
                    })}
                  </div>
                </div>
              </div>
            ))}
            {(!filteredActivities || filteredActivities.length === 0) && (
              <div className="text-center py-12 text-slate-400">
                <div className="text-4xl mb-2">📊</div>
                <p>暂无系统活动</p>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Auto refresh indicator */}
      <div className="fixed bottom-4 right-4 text-xs text-slate-400 bg-white px-3 py-1.5 rounded-full shadow-sm">
        🔄 每 {activeTab === 'runtime' ? 3 : 5} 秒自动刷新
      </div>
    </div>
  )
}