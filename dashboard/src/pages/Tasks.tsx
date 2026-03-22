import { useQuery } from '@tanstack/react-query'
import { Clock, CheckCircle2, XCircle, Loader2, ExternalLink, GitBranch, Play, TestTube } from 'lucide-react'
import axios from 'axios'

interface Task {
  id: string
  title: string
  status: string
  assigned_agent: string
  created_at: string
  updated_at: string
  github_url?: string
  github_issue_number?: number
  branch?: string
  pr_url?: string
  parent_requirement?: string
  summary?: string
}

interface TasksResponse {
  tasks: Task[]
  total: number
}

const statusConfig: Record<string, { label: string; icon: typeof Clock; color: string }> = {
  pending: { label: '待处理', icon: Clock, color: 'text-slate-600 bg-slate-100' },
  analyzing: { label: '分析中', icon: Loader2, color: 'text-blue-600 bg-blue-100' },
  assigned: { label: '已分配', icon: CheckCircle2, color: 'text-purple-600 bg-purple-100' },
  in_progress: { label: '进行中', icon: Loader2, color: 'text-yellow-600 bg-yellow-100' },
  submitted: { label: '已提交', icon: CheckCircle2, color: 'text-cyan-600 bg-cyan-100' },
  testing: { label: '测试中', icon: TestTube, color: 'text-orange-600 bg-orange-100' },
  tested: { label: '测试通过', icon: CheckCircle2, color: 'text-green-600 bg-green-100' },
  completed: { label: '已完成', icon: CheckCircle2, color: 'text-green-700 bg-green-200' },
  failed: { label: '失败', icon: XCircle, color: 'text-red-600 bg-red-100' },
}

const agentNames: Record<string, string> = {
  architect: '架构师',
  backend: '后端开发',
  frontend: '前端开发',
  tester: '测试工程师',
}

const kanbanColumns = [
  { id: 'pending', title: '待处理' },
  { id: 'in_progress', title: '进行中' },
  { id: 'submitted', title: '已提交' },
  { id: 'testing', title: '测试中' },
  { id: 'tested', title: '测试通过' },
  { id: 'completed', title: '已完成' },
]

export default function Tasks() {
  const { data, isLoading, refetch } = useQuery<TasksResponse>({
    queryKey: ['tasks'],
    queryFn: async () => {
      const response = await axios.get('/api/v1/tasks')
      return response.data
    },
    refetchInterval: 10000, // 每10秒刷新
  })

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="animate-pulse">
          <div className="h-8 bg-slate-200 rounded w-1/4 mb-6" />
          <div className="grid grid-cols-6 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-64 bg-slate-200 rounded-lg" />
            ))}
          </div>
        </div>
      </div>
    )
  }

  const tasks = data?.tasks || []

  // 按状态分组任务
  const tasksByStatus = kanbanColumns.reduce((acc, col) => {
    acc[col.id] = tasks.filter(task => task.status === col.id)
    return acc
  }, {} as Record<string, Task[]>)

  return (
    <div className="p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">任务看板</h1>
          <p className="text-slate-500 mt-1">实时任务状态（同步 GitHub Project）</p>
        </div>
        <button
          onClick={() => refetch()}
          className="px-4 py-2 border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-50"
        >
          刷新
        </button>
      </div>

      {/* Kanban Board */}
      <div className="grid grid-cols-6 gap-4 overflow-x-auto pb-4">
        {kanbanColumns.map((column) => (
          <div key={column.id} className="min-w-[250px]">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-medium text-slate-700">{column.title}</h3>
              <span className="px-2 py-0.5 bg-slate-100 rounded-full text-sm text-slate-600">
                {tasksByStatus[column.id]?.length || 0}
              </span>
            </div>
            <div className="space-y-3">
              {tasksByStatus[column.id]?.map((task) => {
                const config = statusConfig[task.status] || statusConfig.pending
                const Icon = config.icon

                return (
                  <div
                    key={task.id}
                    className="bg-white rounded-lg shadow-sm border border-slate-200 p-4 hover:shadow-md transition-shadow"
                  >
                    <div className="flex items-start justify-between mb-2">
                      <span className="font-medium text-slate-900 text-sm line-clamp-2">
                        {task.title}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 mb-2">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs ${config.color}`}>
                        <Icon className={`w-3 h-3 ${task.status === 'in_progress' || task.status === 'analyzing' ? 'animate-spin' : ''}`} />
                        {agentNames[task.assigned_agent] || task.assigned_agent}
                      </span>
                    </div>

                    {/* GitHub 链接 */}
                    {task.github_url && (
                      <a
                        href={task.github_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-primary-600 hover:text-primary-700 mb-2"
                      >
                        <ExternalLink className="w-3 h-3" />
                        #{task.github_issue_number}
                      </a>
                    )}

                    {/* 分支信息 */}
                    {task.branch && (
                      <div className="flex items-center gap-1 text-xs text-slate-500 mb-2">
                        <GitBranch className="w-3 h-3" />
                        <span className="truncate">{task.branch}</span>
                      </div>
                    )}

                    {/* PR 链接 */}
                    {task.pr_url && (
                      <a
                        href={task.pr_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-green-600 hover:text-green-700"
                      >
                        <Play className="w-3 h-3" />
                        查看 PR
                      </a>
                    )}

                    <div className="text-xs text-slate-400 mt-2">
                      {new Date(task.updated_at).toLocaleString('zh-CN')}
                    </div>
                  </div>
                )
              })}

              {tasksByStatus[column.id]?.length === 0 && (
                <div className="bg-slate-50 rounded-lg border border-dashed border-slate-200 p-4 text-center text-slate-400 text-sm">
                  暂无任务
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* 统计摘要 */}
      <div className="mt-8 grid grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-4">
          <div className="text-2xl font-bold text-slate-900">{tasks.length}</div>
          <div className="text-sm text-slate-500">总任务数</div>
        </div>
        <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-4">
          <div className="text-2xl font-bold text-yellow-600">
            {tasks.filter(t => t.status === 'in_progress').length}
          </div>
          <div className="text-sm text-slate-500">进行中</div>
        </div>
        <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-4">
          <div className="text-2xl font-bold text-orange-600">
            {tasks.filter(t => t.status === 'testing').length}
          </div>
          <div className="text-sm text-slate-500">测试中</div>
        </div>
        <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-4">
          <div className="text-2xl font-bold text-green-600">
            {tasks.filter(t => t.status === 'completed' || t.status === 'tested').length}
          </div>
          <div className="text-sm text-slate-500">已完成</div>
        </div>
      </div>
    </div>
  )
}