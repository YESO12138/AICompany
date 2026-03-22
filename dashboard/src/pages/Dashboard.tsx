import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { useState } from 'react'

interface Stats {
  total_tasks: number
  active_tasks: number
  completed_tasks: number
  failed_tasks: number
}

interface AgentStatus {
  status: string
  work_status?: string
  current_task?: string
  task_title?: string
  last_heartbeat?: string
}

interface DashboardData {
  stats: Stats
  agents: Record<string, AgentStatus>
}

const agentConfig = {
  architect: { icon: '👔', label: 'Leader', color: 'purple' },
  backend: { icon: '⚙️', label: 'Backend', color: 'green' },
  frontend: { icon: '🎨', label: 'Frontend', color: 'yellow' },
  tester: { icon: '🧪', label: 'Tester', color: 'red' },
}

export default function Dashboard() {
  const queryClient = useQueryClient()
  const [requirement, setRequirement] = useState('')

  const { data } = useQuery<DashboardData>({
    queryKey: ['dashboard-stats'],
    queryFn: async () => {
      const res = await fetch('/api/v1/dashboard/stats')
      if (!res.ok) throw new Error('Failed to fetch')
      return res.json()
    },
    refetchInterval: 5000,
  })

  const { data: requirements } = useQuery<{requirements: Array<{id: string, title: string, description?: string, content?: string, status: string}>}>({
    queryKey: ['requirements'],
    queryFn: async () => {
      const res = await fetch('/api/v1/requirements')
      if (!res.ok) return { requirements: [] }
      return res.json()
    },
    refetchInterval: 5000,
  })

  const { data: reports } = useQuery<{reports: Array<{agent: string, task_id?: string, task_title?: string, summary?: string, content?: string, timestamp?: string, time?: string}>}>({
    queryKey: ['work-reports'],
    queryFn: async () => {
      const res = await fetch('/api/v1/work-reports')
      if (!res.ok) return { reports: [] }
      return res.json()
    },
    refetchInterval: 5000,
  })

  const submitRequirement = useMutation({
    mutationFn: async (content: string) => {
      const res = await fetch('/api/v1/requirements', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: content.slice(0, 50) + (content.length > 50 ? '...' : ''),
          description: content,
        }),
      })
      return res.json()
    },
    onSuccess: () => {
      setRequirement('')
      queryClient.invalidateQueries({ queryKey: ['requirements'] })
    },
  })

  const stats = data?.stats || { total_tasks: 0, active_tasks: 0, completed_tasks: 0, failed_tasks: 0 }
  const agents = data?.agents || {}

  // 计算各状态人数
  const statusCounts = { idle: 0, busy: 0, offline: 0 }
  Object.values(agents).forEach((agent) => {
    // 使用 work_status 字段判断工作状态
    const workStatus = agent.work_status || agent.status
    if (agent.status === 'offline' || agent.status === 'error') {
      statusCounts.offline++
    } else if (workStatus === 'busy' || workStatus === 'working') {
      statusCounts.busy++
    } else {
      statusCounts.idle++
    }
  })

  return (
    <div className="min-h-screen bg-[#0a0a0f] text-white relative overflow-hidden">
      {/* 背景效果 */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute inset-0 bg-gradient-to-br from-indigo-900/20 via-transparent to-emerald-900/10" />
        <div
          className="absolute inset-0 opacity-[0.02]"
          style={{
            backgroundImage: 'linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)',
            backgroundSize: '50px 50px'
          }}
        />
      </div>

      <div className="relative z-10 flex min-h-screen">
        {/* 左侧面板 */}
        <div className="w-[400px] flex-shrink-0 p-5 space-y-4">
          {/* 老板位面板 */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="bg-gradient-to-b from-purple-900/50 to-purple-950/50 backdrop-blur-xl rounded-2xl p-5 border border-white/5"
          >
            <h3 className="text-xs uppercase tracking-widest text-pink-300 mb-4 flex items-center gap-2">
              <span>👑</span> 老板位 - 发布需求
            </h3>
            <textarea
              value={requirement}
              onChange={(e) => setRequirement(e.target.value)}
              placeholder="输入您的需求，Leader 将进行任务拆解和分配..."
              className="w-full h-20 bg-black/30 border border-white/10 rounded-xl p-3 text-sm text-white placeholder-gray-500 resize-none focus:outline-none focus:border-amber-500/50"
            />
            <div className="flex items-center gap-3 mt-3">
              <button
                onClick={() => requirement && submitRequirement.mutate(requirement)}
                disabled={!requirement || submitRequirement.isPending}
                className="flex-1 py-2.5 bg-gradient-to-r from-amber-500 to-amber-600 rounded-xl text-sm font-medium flex items-center justify-center gap-2 hover:shadow-lg hover:shadow-amber-500/20 transition disabled:opacity-50"
              >
                <span>🚀</span> 发布需求
              </button>
              <span className="text-xs text-gray-500">{requirement.length}/500</span>
            </div>

            {/* 需求列表 */}
            {requirements?.requirements && requirements.requirements.length > 0 && (
              <div className="mt-4 space-y-2 max-h-32 overflow-y-auto">
                {requirements.requirements.slice(0, 3).map((req) => (
                  <div key={req.id} className="bg-black/20 rounded-lg p-2.5 border-l-2 border-amber-500">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-pink-300">#{req.id}</span>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded ${
                        req.status === 'pending' ? 'bg-yellow-500/20 text-yellow-300' :
                        req.status === 'processing' ? 'bg-indigo-500/20 text-indigo-300' :
                        'bg-green-500/20 text-green-300'
                      }`}>
                        {req.status === 'pending' ? '待处理' : req.status === 'processing' ? '处理中' : '已完成'}
                      </span>
                    </div>
                    <p className="text-xs text-gray-300 truncate">{req.description || req.content}</p>
                  </div>
                ))}
              </div>
            )}
          </motion.div>

          {/* 工作简报 */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
            className="bg-gradient-to-b from-slate-800/50 to-slate-900/50 backdrop-blur-xl rounded-2xl p-5 border border-white/5 flex-1 max-h-[300px] flex flex-col"
          >
            <h3 className="text-xs uppercase tracking-widest text-gray-400 mb-4 flex items-center justify-between">
              <span>📋 工作简报</span>
              <span className="text-[10px] text-gray-500 cursor-pointer hover:text-red-400">清空</span>
            </h3>
            <div className="flex-1 overflow-y-auto space-y-2">
              {reports?.reports && reports.reports.length > 0 ? (
                reports.reports.map((report, i) => (
                  <div key={i} className={`bg-black/20 rounded-xl p-3 border-l-2 ${
                    report.agent === 'architect' ? 'border-purple-500' :
                    report.agent === 'backend' ? 'border-green-500' :
                    report.agent === 'frontend' ? 'border-yellow-500' :
                    'border-red-500'
                  }`}>
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`text-[10px] px-2 py-0.5 rounded-full ${
                        report.agent === 'architect' ? 'bg-purple-500/20 text-purple-300' :
                        report.agent === 'backend' ? 'bg-green-500/20 text-green-300' :
                        report.agent === 'frontend' ? 'bg-yellow-500/20 text-yellow-300' :
                        'bg-red-500/20 text-red-300'
                      }`}>
                        {agentConfig[report.agent as keyof typeof agentConfig]?.label || report.agent}
                      </span>
                      <span className="text-[10px] text-gray-500 ml-auto">
                        {report.timestamp ? new Date(report.timestamp).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }) : ''}
                      </span>
                    </div>
                    {report.task_title && (
                      <div className="text-[10px] text-gray-500 mb-1 truncate">📋 {report.task_title}</div>
                    )}
                    <p className="text-xs text-gray-300">{report.summary || report.content}</p>
                  </div>
                ))
              ) : (
                <div className="text-center text-gray-600 py-8 text-sm">暂无工作记录</div>
              )}
            </div>
          </motion.div>
        </div>

        {/* 中间办公室区域 */}
        <div className="flex-1 flex flex-col items-center justify-center p-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6 text-center"
          >
            <h1 className="text-2xl font-semibold tracking-wide flex items-center gap-3">
              <span className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse shadow-lg shadow-emerald-500/50" />
              <span className="bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
                AICompany Agent Office
              </span>
            </h1>
            <p className="text-gray-500 text-sm mt-2">实时监控 Agent 工作状态</p>
          </motion.div>

          {/* 办公室 */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.2 }}
            className="bg-gradient-to-b from-slate-800/60 to-slate-900/60 backdrop-blur-xl rounded-3xl p-8 border border-white/5 shadow-2xl"
          >
            <div className="grid grid-cols-2 gap-6">
              {Object.entries(agents).map(([name, agentStatus], index) => {
                const config = agentConfig[name as keyof typeof agentConfig] || { icon: '👤', label: name, color: 'gray' }

                // 状态判断 - 使用 work_status
                const workStatus = agentStatus.work_status || agentStatus.status
                let displayStatus: 'idle' | 'busy' | 'offline' = 'idle'
                if (agentStatus.status === 'offline' || agentStatus.status === 'error') {
                  displayStatus = 'offline'
                } else if (workStatus === 'busy' || workStatus === 'working') {
                  displayStatus = 'busy'
                }

                return (
                  <motion.div
                    key={name}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 + index * 0.1 }}
                    className={`relative bg-gradient-to-b from-slate-700/50 to-slate-800/50 rounded-2xl p-5 w-64 border-t-2 ${
                      config.color === 'purple' ? 'border-purple-500' :
                      config.color === 'green' ? 'border-green-500' :
                      config.color === 'yellow' ? 'border-yellow-500' :
                      'border-red-500'
                    } hover:-translate-y-2 transition-transform duration-300`}
                  >
                    {/* 头部 */}
                    <div className="flex items-center justify-between mb-4">
                      <span className="font-medium flex items-center gap-2">
                        <span>{config.icon}</span>
                        {config.label}
                      </span>
                      <span className={`text-[10px] font-medium px-3 py-1 rounded-full ${
                        displayStatus === 'idle' ? 'bg-green-500/20 text-green-400 border border-green-500/30' :
                        displayStatus === 'busy' ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 animate-pulse' :
                        'bg-red-500/20 text-red-400 border border-red-500/30'
                      }`}>
                        {displayStatus === 'idle' ? '空闲' : displayStatus === 'busy' ? '工作中' : '异常'}
                      </span>
                    </div>

                    {/* 像素小人 */}
                    <PixelCharacter status={displayStatus} color={config.color} />

                    {/* 任务信息 - 显示 task_title */}
                    <div className="mt-4 bg-black/20 rounded-xl p-3">
                      <div className="text-[10px] text-gray-500 uppercase tracking-wider">当前任务</div>
                      <div className="text-sm text-gray-300 mt-1 truncate" title={agentStatus.task_title || agentStatus.current_task || ''}>
                        {agentStatus.task_title || agentStatus.current_task || (displayStatus === 'busy' ? '正在处理...' : '暂无任务')}
                      </div>
                    </div>
                  </motion.div>
                )
              })}
            </div>
          </motion.div>
        </div>

        {/* 右侧统计面板 */}
        <div className="w-[280px] flex-shrink-0 p-5">
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="bg-gradient-to-b from-slate-800/50 to-slate-900/50 backdrop-blur-xl rounded-2xl p-5 border border-white/5"
          >
            <h3 className="text-xs uppercase tracking-widest text-gray-400 mb-5">📊 团队状态</h3>

            <div className="space-y-3">
              <div className="flex items-center gap-3 p-3 bg-white/5 rounded-xl hover:bg-white/10 transition">
                <span className="w-2.5 h-2.5 bg-green-500 rounded-full shadow-lg shadow-green-500/50" />
                <span className="text-sm text-gray-400">空闲摸鱼</span>
                <span className="ml-auto text-lg font-bold bg-gradient-to-r from-white to-gray-400 bg-clip-text text-transparent">
                  {statusCounts.idle}
                </span>
              </div>
              <div className="flex items-center gap-3 p-3 bg-white/5 rounded-xl hover:bg-white/10 transition">
                <span className="w-2.5 h-2.5 bg-yellow-500 rounded-full shadow-lg shadow-yellow-500/50" />
                <span className="text-sm text-gray-400">努力工作中</span>
                <span className="ml-auto text-lg font-bold bg-gradient-to-r from-white to-gray-400 bg-clip-text text-transparent">
                  {statusCounts.busy}
                </span>
              </div>
              <div className="flex items-center gap-3 p-3 bg-white/5 rounded-xl hover:bg-white/10 transition">
                <span className="w-2.5 h-2.5 bg-red-500 rounded-full shadow-lg shadow-red-500/50" />
                <span className="text-sm text-gray-400">状态异常</span>
                <span className="ml-auto text-lg font-bold bg-gradient-to-r from-white to-gray-400 bg-clip-text text-transparent">
                  {statusCounts.offline}
                </span>
              </div>
            </div>

            <div className="mt-6 pt-5 border-t border-white/5">
              <h3 className="text-xs uppercase tracking-widest text-gray-400 mb-4">📈 任务统计</h3>
              <div className="grid grid-cols-2 gap-3">
                <div className="bg-black/20 rounded-xl p-3 text-center">
                  <div className="text-xl font-bold text-blue-400">{stats.total_tasks}</div>
                  <div className="text-[10px] text-gray-500 mt-1">总任务</div>
                </div>
                <div className="bg-black/20 rounded-xl p-3 text-center">
                  <div className="text-xl font-bold text-yellow-400">{stats.active_tasks}</div>
                  <div className="text-[10px] text-gray-500 mt-1">进行中</div>
                </div>
                <div className="bg-black/20 rounded-xl p-3 text-center">
                  <div className="text-xl font-bold text-green-400">{stats.completed_tasks}</div>
                  <div className="text-[10px] text-gray-500 mt-1">已完成</div>
                </div>
                <div className="bg-black/20 rounded-xl p-3 text-center">
                  <div className="text-xl font-bold text-red-400">{stats.failed_tasks}</div>
                  <div className="text-[10px] text-gray-500 mt-1">失败</div>
                </div>
              </div>
            </div>
          </motion.div>

          <div className="mt-4 text-center text-xs text-gray-600">
            自动刷新间隔: 5秒
          </div>
        </div>
      </div>
    </div>
  )
}

// 像素小人组件
function PixelCharacter({ status, color }: { status: 'idle' | 'busy' | 'offline', color: string }) {
  const colorClass = {
    purple: 'from-indigo-400 to-purple-500',
    green: 'from-emerald-400 to-green-500',
    yellow: 'from-amber-400 to-yellow-500',
    red: 'from-red-400 to-rose-500',
  }[color] || 'from-gray-400 to-gray-500'

  return (
    <div className={`h-32 flex justify-center items-end relative ${status}`}>
      {/* 电脑显示器 */}
      <div className="absolute bottom-2 right-4 w-12 h-8 bg-gradient-to-b from-slate-800 to-slate-900 border border-slate-600 rounded overflow-hidden">
        <div className="w-full h-full p-1">
          <div className="flex flex-col gap-0.5">
            {[80, 60, 70, 50].map((w, i) => (
              <motion.div
                key={i}
                className="h-0.5 bg-green-500/50 rounded"
                style={{ width: `${w}%` }}
                animate={status === 'busy' ? { opacity: [0.3, 0.9, 0.3] } : {}}
                transition={{ duration: 0.25, repeat: Infinity, delay: i * 0.05 }}
              />
            ))}
          </div>
        </div>
      </div>

      {/* 咖啡杯 - 仅空闲时显示 */}
      {status === 'idle' && (
        <motion.div
          className="absolute bottom-2 left-6"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <div className="relative">
            <motion.div
              className="absolute -top-2 left-1/2 -translate-x-1/2 flex gap-0.5"
              animate={{ y: [-2, -4, -2], opacity: [0.5, 1, 0.5] }}
              transition={{ duration: 1.5, repeat: Infinity }}
            >
              <div className="w-0.5 h-1.5 bg-white/60 rounded" />
              <div className="w-0.5 h-1.5 bg-white/60 rounded" />
              <div className="w-0.5 h-1.5 bg-white/60 rounded" />
            </motion.div>
            <div className="w-4 h-5 bg-white rounded-b-sm" />
          </div>
        </motion.div>
      )}

      {/* 小人身体 */}
      <motion.div
        className="relative"
        animate={status === 'idle' ? { rotate: [-2, 2, -2] } : {}}
        transition={{ duration: 2.5, repeat: Infinity }}
      >
        {/* 头 */}
        <motion.div
          className={`w-7 h-7 bg-gradient-to-b from-amber-200 to-amber-300 rounded-full mx-auto mb-0.5 relative shadow-inner ${status === 'offline' ? 'grayscale opacity-40' : ''}`}
          animate={status === 'busy' ? { y: [0, 1, 0] } : {}}
          transition={{ duration: 0.3, repeat: Infinity }}
        >
          {/* 眼睛 */}
          {status === 'offline' ? (
            <div className="absolute top-2.5 left-1 right-1 flex justify-between text-[8px] text-gray-400">
              <span>✕</span>
              <span>✕</span>
            </div>
          ) : (
            <div className="absolute top-2.5 left-1.5 right-1.5 flex justify-between">
              <div className="w-1.5 h-1.5 bg-slate-800 rounded-full" />
              <div className="w-1.5 h-1.5 bg-slate-800 rounded-full" />
            </div>
          )}
          {/* 嘴巴 */}
          <div className={`absolute bottom-1.5 left-1/2 -translate-x-1/2 rounded-full ${
            status === 'idle' ? 'w-1.5 h-1 bg-rose-400' :
            status === 'busy' ? 'w-1 h-1 bg-rose-400' :
            'w-1.5 h-0.5 bg-rose-400'
          }`} />

          {/* ZZZ - 离线时显示 */}
          {status === 'offline' && (
            <motion.div
              className="absolute -top-3 -right-2 text-[10px] font-bold text-gray-500"
              animate={{ y: [0, -3, 0], opacity: [0.5, 1, 0.5] }}
              transition={{ duration: 1.5, repeat: Infinity }}
            >
              z z z
            </motion.div>
          )}
        </motion.div>

        {/* 身体 */}
        <div className={`w-6 h-6 bg-gradient-to-b ${colorClass} rounded-md mx-auto relative shadow-md ${status === 'offline' ? 'grayscale opacity-40' : ''}`}>
          {/* 手臂 */}
          <div className="absolute top-1 w-full flex justify-between">
            <motion.div
              className="w-1.5 h-4 bg-gradient-to-b from-amber-200 to-amber-300 rounded"
              animate={status === 'busy' ? { rotate: [-20, 20, -20] } : status === 'idle' ? { rotate: [-60, -60, 10] } : { rotate: -10 }}
              transition={{ duration: status === 'busy' ? 0.15 : 3, repeat: Infinity, repeatDelay: status === 'idle' ? 0.5 : 0 }}
            />
            <motion.div
              className="w-1.5 h-4 bg-gradient-to-b from-amber-200 to-amber-300 rounded"
              animate={status === 'busy' ? { rotate: [20, -20, 20] } : { rotate: 10 }}
              transition={{ duration: status === 'busy' ? 0.15 : 0, repeat: Infinity, delay: status === 'busy' ? 0.075 : 0 }}
            />
          </div>
        </div>

        {/* 腿 */}
        <div className="flex justify-center gap-1 mt-0.5">
          <div className={`w-2 h-4 bg-gradient-to-b from-slate-600 to-slate-700 rounded-sm ${status === 'offline' ? 'grayscale opacity-40' : ''}`} />
          <div className={`w-2 h-4 bg-gradient-to-b from-slate-600 to-slate-700 rounded-sm ${status === 'offline' ? 'grayscale opacity-40' : ''}`} />
        </div>
      </motion.div>
    </div>
  )
}