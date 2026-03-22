import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Send, Loader2, CheckCircle2, ExternalLink, GitBranch } from 'lucide-react'
import axios from 'axios'

interface Requirement {
  id: string
  title: string
  description: string
  priority: string
  status: string
  github_url?: string
  github_issue_number?: number
  branch?: string
  created_at: string
  subtasks?: string[]
}

interface RequirementsResponse {
  requirements: Requirement[]
  total: number
}

const statusConfig: Record<string, { label: string; color: string }> = {
  draft: { label: '草稿', color: 'text-slate-600 bg-slate-100' },
  submitted: { label: '已提交', color: 'text-blue-600 bg-blue-100' },
  analyzing: { label: '分析中', color: 'text-yellow-600 bg-yellow-100' },
  analyzed: { label: '已分析', color: 'text-purple-600 bg-purple-100' },
  developing: { label: '开发中', color: 'text-orange-600 bg-orange-100' },
  testing: { label: '测试中', color: 'text-cyan-600 bg-cyan-100' },
  completed: { label: '已完成', color: 'text-green-600 bg-green-100' },
  failed: { label: '失败', color: 'text-red-600 bg-red-100' },
}

export default function Requirements() {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [priority, setPriority] = useState('medium')
  const [showList, setShowList] = useState(false)

  const mutation = useMutation({
    mutationFn: async (data: { title: string; description: string; priority: string }) => {
      const response = await axios.post('/api/v1/requirements', data)
      return response.data
    },
  })

  const { data: requirementsData, refetch } = useQuery<RequirementsResponse>({
    queryKey: ['requirements'],
    queryFn: async () => {
      const response = await axios.get('/api/v1/requirements')
      return response.data
    },
    enabled: showList,
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate({ title, description, priority })
  }

  if (showList) {
    return (
      <div className="p-8">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">需求列表</h1>
            <p className="text-slate-500 mt-1">查看所有需求状态</p>
          </div>
          <button
            onClick={() => setShowList(false)}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
          >
            提交新需求
          </button>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
          {requirementsData?.requirements.length === 0 ? (
            <div className="p-8 text-center text-slate-500">
              暂无需求
            </div>
          ) : (
            <table className="w-full">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr>
                  <th className="text-left px-6 py-4 text-sm font-medium text-slate-600">
                    需求标题
                  </th>
                  <th className="text-left px-6 py-4 text-sm font-medium text-slate-600">
                    状态
                  </th>
                  <th className="text-left px-6 py-4 text-sm font-medium text-slate-600">
                    GitHub
                  </th>
                  <th className="text-left px-6 py-4 text-sm font-medium text-slate-600">
                    分支
                  </th>
                  <th className="text-left px-6 py-4 text-sm font-medium text-slate-600">
                    创建时间
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {requirementsData?.requirements.map((req) => {
                  const status = statusConfig[req.status] || statusConfig.submitted
                  return (
                    <tr key={req.id} className="hover:bg-slate-50">
                      <td className="px-6 py-4">
                        <div className="font-medium text-slate-900">{req.title}</div>
                        <div className="text-sm text-slate-500 truncate max-w-xs">
                          {req.description.substring(0, 50)}...
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-2.5 py-1 rounded-full text-sm ${status.color}`}>
                          {status.label}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        {req.github_url ? (
                          <a
                            href={req.github_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-primary-600 hover:text-primary-700"
                          >
                            #{req.github_issue_number}
                            <ExternalLink className="w-4 h-4" />
                          </a>
                        ) : (
                          <span className="text-slate-400">-</span>
                        )}
                      </td>
                      <td className="px-6 py-4">
                        {req.branch ? (
                          <span className="inline-flex items-center gap-1 text-slate-600">
                            <GitBranch className="w-4 h-4" />
                            {req.branch}
                          </span>
                        ) : (
                          <span className="text-slate-400">-</span>
                        )}
                      </td>
                      <td className="px-6 py-4 text-slate-500 text-sm">
                        {new Date(req.created_at).toLocaleString('zh-CN')}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">需求提交</h1>
          <p className="text-slate-500 mt-1">提交新需求，AI 团队将自动处理</p>
        </div>
        <button
          onClick={() => {
            setShowList(true)
            refetch()
          }}
          className="px-4 py-2 border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-50"
        >
          查看需求列表
        </button>
      </div>

      <div className="max-w-2xl">
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          {mutation.isSuccess ? (
            <div className="text-center py-8">
              <CheckCircle2 className="w-16 h-16 text-green-500 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-slate-900 mb-2">
                需求已提交
              </h3>
              <p className="text-slate-500 mb-4">
                需求 ID: {mutation.data?.requirement_id}
              </p>
              <p className="text-sm text-slate-400 mb-4">
                架构师正在分析需求，请稍后查看任务分解结果
              </p>
              <button
                onClick={() => {
                  mutation.reset()
                  setTitle('')
                  setDescription('')
                }}
                className="text-primary-600 hover:text-primary-700 font-medium"
              >
                提交新需求
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  需求标题
                </label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  placeholder="简短描述需求"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  详细描述
                </label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-4 py-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 min-h-[200px]"
                  placeholder="详细描述需求背景、功能要求、验收标准等..."
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-2">
                  优先级
                </label>
                <div className="flex gap-4">
                  {[
                    { value: 'low', label: '低' },
                    { value: 'medium', label: '中' },
                    { value: 'high', label: '高' },
                  ].map((option) => (
                    <label
                      key={option.value}
                      className={`flex-1 text-center py-2 rounded-lg cursor-pointer border ${
                        priority === option.value
                          ? 'bg-primary-50 border-primary-500 text-primary-700'
                          : 'border-slate-300 text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      <input
                        type="radio"
                        name="priority"
                        value={option.value}
                        checked={priority === option.value}
                        onChange={(e) => setPriority(e.target.value)}
                        className="sr-only"
                      />
                      {option.label}
                    </label>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                disabled={mutation.isPending || !title || !description}
                className="w-full flex items-center justify-center gap-2 px-6 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {mutation.isPending ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    提交中...
                  </>
                ) : (
                  <>
                    <Send className="w-5 h-5" />
                    提交需求
                  </>
                )}
              </button>

              {mutation.isError && (
                <p className="text-red-600 text-sm">
                  提交失败，请重试
                </p>
              )}
            </form>
          )}
        </div>
      </div>
    </div>
  )
}