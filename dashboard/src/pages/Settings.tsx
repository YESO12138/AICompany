import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Settings as SettingsIcon, Save, RefreshCw, Check, X, ExternalLink } from 'lucide-react'

// Agent 配置类型
interface AgentConfig {
  model: string
  provider: string
  api_key?: string
  api_base?: string
  temperature: number
  reasoning_effort: string | null
  max_tokens: number
  context_window_tokens: number
}

interface DefaultsConfig extends AgentConfig {
  workspace: string
  max_tool_iterations: number
}

interface AgentConfigs {
  defaults: DefaultsConfig
  architect: AgentConfig
  backend: AgentConfig
  frontend: AgentConfig
  tester: AgentConfig
}

// Provider 配置类型
interface ProviderConfig {
  api_key_masked: string
  api_key_set: boolean
  api_base: string | null
  extra_headers: Record<string, string> | null
  verified?: boolean  // 是否已验证
}

// Git 配置类型
interface GitConfig {
  token_masked: string
  token_set: boolean
  project_id: string
  repository: string
}

// Webhook 配置类型
interface WebhookConfig {
  secret_masked: string
  secret_set: boolean
  enabled: boolean
  webhook_url: string
}

interface WebhookEvent {
  id: string
  event_type: string
  action: string | null
  repository: string
  sender: string
  timestamp: string
  processed: boolean
}

interface GitRepo {
  id: number
  name: string
  url: string
}

interface GitProject {
  id: string
  title: string
  number: number
  url: string
}

interface GitUser {
  login: string
  name: string | null
  avatar_url: string
}

const AGENT_NAMES = ['architect', 'backend', 'frontend', 'tester'] as const
const AGENT_LABELS: Record<string, string> = {
  architect: '架构师',
  backend: '后端开发',
  frontend: '前端开发',
  tester: '测试工程师'
}

const AGENT_ICONS: Record<string, string> = {
  architect: '👔',
  backend: '⚙️',
  frontend: '🎨',
  tester: '🧪'
}

const PROVIDER_NAMES = ['openrouter', 'anthropic', 'openai', 'deepseek', 'zhipu', 'dashscope', 'ollama', 'custom']
const PROVIDER_LABELS: Record<string, string> = {
  openrouter: 'OpenRouter',
  anthropic: 'Anthropic',
  openai: 'OpenAI',
  deepseek: 'DeepSeek',
  zhipu: '智谱 AI',
  dashscope: '阿里云灵积',
  ollama: 'Ollama (本地)',
  custom: '自定义'
}

export default function Settings() {
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'agents' | 'endpoints' | 'providers' | 'git' | 'webhook'>('agents')
  const [selectedAgent, setSelectedAgent] = useState<string>('defaults')
  const [selectedProvider, setSelectedProvider] = useState<string>('openrouter')
  const [verifiedProviders, setVerifiedProviders] = useState<Record<string, boolean>>({})

  // 获取 Agent 配置
  const { data: agentConfigs, isLoading: loadingAgents } = useQuery<{
    agents: AgentConfigs
  }>({
    queryKey: ['agent-configs'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/agents')
      if (!res.ok) throw new Error('Failed to fetch agent configs')
      return res.json()
    }
  })

  // 获取 Provider 配置
  const { data: providerConfigs, isLoading: loadingProviders } = useQuery<{
    providers: Record<string, ProviderConfig>
  }>({
    queryKey: ['provider-configs'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/providers/full')
      if (!res.ok) throw new Error('Failed to fetch provider configs')
      return res.json()
    }
  })

  // 获取 Git 配置
  const { data: gitConfig, isLoading: loadingGit } = useQuery<{
    git: GitConfig
  }>({
    queryKey: ['git-config'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/git')
      if (!res.ok) throw new Error('Failed to fetch git config')
      return res.json()
    }
  })

  // 获取 Webhook 配置
  const { data: webhookConfig, isLoading: loadingWebhook } = useQuery<{
    webhook: WebhookConfig
  }>({
    queryKey: ['webhook-config'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/webhook')
      if (!res.ok) throw new Error('Failed to fetch webhook config')
      return res.json()
    }
  })

  // 获取 Webhook 事件列表
  const { data: webhookEvents, isLoading: loadingEvents } = useQuery<{
    events: WebhookEvent[]
  }>({
    queryKey: ['webhook-events'],
    queryFn: async () => {
      const res = await fetch('/api/v1/webhook/events?limit=10')
      if (!res.ok) throw new Error('Failed to fetch webhook events')
      return res.json()
    }
  })

  // 更新 Agent 配置
  const updateAgent = useMutation({
    mutationFn: async (data: { agent: string; config: Partial<AgentConfig> }) => {
      const endpoint = data.agent === 'defaults'
        ? '/api/v1/config/defaults'
        : `/api/v1/config/agents/${data.agent}`

      const res = await fetch(endpoint, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data.config)
      })
      if (!res.ok) throw new Error('Failed to update')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent-configs'] })
    }
  })

  // 更新 Provider 配置
  const updateProvider = useMutation({
    mutationFn: async (data: { provider: string; config: { api_key?: string; api_base?: string } }) => {
      const res = await fetch(`/api/v1/config/providers/${data.provider}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data.config)
      })
      if (!res.ok) throw new Error('Failed to update')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['provider-configs'] })
    }
  })

  // 更新 Git 配置
  const updateGit = useMutation({
    mutationFn: async (data: { token?: string; project_id?: string; repository?: string }) => {
      const res = await fetch('/api/v1/config/git', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!res.ok) throw new Error('Failed to update')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['git-config'] })
      queryClient.invalidateQueries({ queryKey: ['git-repos'] })
      queryClient.invalidateQueries({ queryKey: ['git-projects'] })
    }
  })

  // 更新 Webhook 配置
  const updateWebhook = useMutation({
    mutationFn: async (data: { secret?: string; enabled?: boolean }) => {
      const res = await fetch('/api/v1/config/webhook', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!res.ok) throw new Error('Failed to update')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['webhook-config'] })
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

      <div className="relative z-10 p-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-purple-500/20">
              <SettingsIcon className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold">系统设置</h1>
              <p className="text-gray-500 text-sm">配置 Agent、LLM 供应商和 GitHub 集成</p>
            </div>
          </div>
        </motion.div>

        {/* Tabs */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mb-8"
        >
          <div className="flex gap-2 bg-slate-800/50 backdrop-blur-xl rounded-xl p-1 w-fit border border-white/5">
            {[
              { key: 'agents', label: 'Agent 配置' },
              { key: 'endpoints', label: '端点配置' },
              { key: 'providers', label: 'LLM 供应商' },
              { key: 'git', label: 'GitHub 集成' },
              { key: 'webhook', label: 'Webhook' },
            ].map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key as typeof activeTab)}
                className={`px-5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  activeTab === tab.key
                    ? 'bg-indigo-500 text-white shadow-lg shadow-indigo-500/20'
                    : 'text-gray-400 hover:text-white hover:bg-white/5'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </motion.div>

        {/* Content */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
          {activeTab === 'agents' && (
            <div className="grid grid-cols-12 gap-6">
              {/* Agent 选择列表 */}
              <div className="col-span-3">
                <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 overflow-hidden">
                  <div className="bg-slate-700/30 px-4 py-3 border-b border-white/5">
                    <h3 className="font-medium text-sm text-gray-300">选择 Agent</h3>
                  </div>
                  <nav className="p-2">
                    <button
                      onClick={() => setSelectedAgent('defaults')}
                      className={`w-full text-left px-4 py-3 rounded-xl transition-all ${
                        selectedAgent === 'defaults'
                          ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                          : 'hover:bg-white/5 text-gray-400 hover:text-white'
                      }`}
                    >
                      <div className="font-medium text-sm">默认配置</div>
                      <div className="text-xs text-gray-500 mt-0.5">所有 Agent 的默认值</div>
                    </button>
                    {AGENT_NAMES.map(name => (
                      <button
                        key={name}
                        onClick={() => setSelectedAgent(name)}
                        className={`w-full text-left px-4 py-3 rounded-xl transition-all ${
                          selectedAgent === name
                            ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                            : 'hover:bg-white/5 text-gray-400 hover:text-white'
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <span>{AGENT_ICONS[name]}</span>
                          <span className="font-medium text-sm">{AGENT_LABELS[name]}</span>
                        </div>
                        <div className="text-xs text-gray-500 mt-0.5 ml-6">
                          {agentConfigs?.agents[name]?.model || '使用默认'}
                        </div>
                      </button>
                    ))}
                  </nav>
                </div>
              </div>

              {/* Agent 配置表单 */}
              <div className="col-span-9">
                {loadingAgents ? (
                  <div className="flex items-center justify-center h-64 bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5">
                    <RefreshCw className="w-8 h-8 animate-spin text-gray-500" />
                  </div>
                ) : agentConfigs && (
                  <AgentConfigForm
                    agentName={selectedAgent}
                    config={agentConfigs.agents[selectedAgent as keyof AgentConfigs]}
                    onSave={(config) => updateAgent.mutate({ agent: selectedAgent, config })}
                    isSaving={updateAgent.isPending}
                  />
                )}
              </div>
            </div>
          )}

          {activeTab === 'endpoints' && <AgentEndpointsConfig />}

          {activeTab === 'providers' && (
            <div className="grid grid-cols-12 gap-6">
              {/* Provider 选择列表 */}
              <div className="col-span-3">
                <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 overflow-hidden">
                  <div className="bg-slate-700/30 px-4 py-3 border-b border-white/5">
                    <h3 className="font-medium text-sm text-gray-300">选择供应商</h3>
                  </div>
                  <nav className="p-2">
                    {PROVIDER_NAMES.map(name => {
                      const config = providerConfigs?.providers[name]
                      const isVerified = verifiedProviders[name]
                      return (
                        <button
                          key={name}
                          onClick={() => setSelectedProvider(name)}
                          className={`w-full text-left px-4 py-3 rounded-xl transition-all ${
                            selectedProvider === name
                              ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                              : 'hover:bg-white/5 text-gray-400 hover:text-white'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-medium text-sm">{PROVIDER_LABELS[name]}</span>
                            {isVerified ? (
                              <span className="text-green-400 flex items-center gap-1" title="已验证">
                                <Check className="w-3.5 h-3.5" />
                              </span>
                            ) : config?.api_key_set ? (
                              <span className="w-2 h-2 rounded-full bg-yellow-500 shadow-lg shadow-yellow-500/50" title="已配置待验证" />
                            ) : null}
                          </div>
                          <div className="text-xs text-gray-500 mt-0.5">
                            {isVerified ? '✅ 已验证' :
                             config?.api_key_set ? '⚠️ 待验证' : '未配置'}
                          </div>
                        </button>
                      )
                    })}
                  </nav>
                </div>
              </div>

              {/* Provider 配置表单 */}
              <div className="col-span-9">
                {loadingProviders ? (
                  <div className="flex items-center justify-center h-64 bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5">
                    <RefreshCw className="w-8 h-8 animate-spin text-gray-500" />
                  </div>
                ) : providerConfigs && (
                  <ProviderConfigForm
                    providerName={selectedProvider}
                    config={providerConfigs.providers[selectedProvider]}
                    onSave={(config) => updateProvider.mutate({ provider: selectedProvider, config })}
                    isSaving={updateProvider.isPending}
                    onVerified={(provider, verified) => {
                      setVerifiedProviders(prev => ({
                        ...prev,
                        [provider]: verified
                      }))
                    }}
                  />
                )}
              </div>
            </div>
          )}

          {activeTab === 'git' && (
            <div className="max-w-3xl mx-auto">
              {loadingGit ? (
                <div className="flex items-center justify-center h-64 bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5">
                  <RefreshCw className="w-8 h-8 animate-spin text-gray-500" />
                </div>
              ) : gitConfig && (
                <GitConfigForm
                  config={gitConfig.git}
                  onSave={(data) => updateGit.mutate(data)}
                  isSaving={updateGit.isPending}
                />
              )}
            </div>
          )}

          {activeTab === 'webhook' && (
            <div className="max-w-3xl mx-auto">
              {loadingWebhook ? (
                <div className="flex items-center justify-center h-64 bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5">
                  <RefreshCw className="w-8 h-8 animate-spin text-gray-500" />
                </div>
              ) : webhookConfig && (
                <WebhookConfigForm
                  config={webhookConfig.webhook}
                  events={webhookEvents?.events || []}
                  loadingEvents={loadingEvents}
                  onSave={(data) => updateWebhook.mutate(data)}
                  isSaving={updateWebhook.isPending}
                />
              )}
            </div>
          )}
        </motion.div>
      </div>
    </div>
  )
}

// Agent 配置表单组件
function AgentConfigForm({
  agentName,
  config,
  onSave,
  isSaving
}: {
  agentName: string
  config: AgentConfig | DefaultsConfig
  onSave: (config: Partial<AgentConfig>) => void
  isSaving: boolean
}) {
  const [form, setForm] = useState(config)
  const [useCustomProvider, setUseCustomProvider] = useState(!!(config as AgentConfig).api_key)
  const [testResult, setTestResult] = useState<{ success: boolean; message?: string; error?: string } | null>(null)
  const [isTesting, setIsTesting] = useState(false)

  const isDefaults = agentName === 'defaults'

  // 同步 config 变化（切换 agent 或重新加载时）
  useEffect(() => {
    setForm(config)
    setUseCustomProvider(!!(config as AgentConfig).api_key)
    setTestResult(null)
  }, [config, agentName])

  // 测试连接
  const handleTest = async () => {
    setIsTesting(true)
    setTestResult(null)
    try {
      const provider = useCustomProvider ? form.provider : form.provider
      // 使用 JSON body 发送模型参数
      const res = await fetch(`/api/v1/config/providers/${provider}/test`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ model: form.model || undefined }),
      })
      const data = await res.json()
      setTestResult(data)
    } catch (e) {
      setTestResult({ success: false, error: '请求失败' })
    } finally {
      setIsTesting(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    // 如果不使用独立配置，清除 api_key 和 api_base
    const dataToSave = { ...form }
    if (!useCustomProvider && !isDefaults) {
      delete (dataToSave as any).api_key
      delete (dataToSave as any).api_base
    }
    onSave(dataToSave)
  }

  return (
    <form onSubmit={handleSubmit} className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
      <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
        {isDefaults ? '⚙️' : AGENT_ICONS[agentName]}
        <span>{isDefaults ? '默认配置' : AGENT_LABELS[agentName]}</span>
      </h2>

      <div className="space-y-6">
        {/* 独立供应商配置开关（非默认配置时显示） */}
        {!isDefaults && (
          <div className="p-4 bg-slate-900/30 rounded-xl border border-white/5">
            <div className="flex items-center justify-between">
              <div>
                <div className="font-medium text-sm">独立 LLM 供应商</div>
                <div className="text-xs text-gray-500 mt-0.5">
                  启用后可为此 Agent 配置独立的 API Key
                </div>
              </div>
              <button
                type="button"
                onClick={() => setUseCustomProvider(!useCustomProvider)}
                className={`relative w-12 h-6 rounded-full transition-colors ${
                  useCustomProvider ? 'bg-indigo-500' : 'bg-slate-700'
                }`}
              >
                <div className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
                  useCustomProvider ? 'left-7' : 'left-1'
                }`} />
              </button>
            </div>
          </div>
        )}

        {/* 供应商选择 */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            LLM 供应商
          </label>
          <select
            value={form.provider}
            onChange={(e) => setForm({ ...form, provider: e.target.value })}
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          >
            {PROVIDER_NAMES.map(p => (
              <option key={p} value={p}>{PROVIDER_LABELS[p]}</option>
            ))}
          </select>
        </div>

        {/* 独立 API Key 配置 */}
        {(useCustomProvider || isDefaults) && (
          <>
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                API Key {isDefaults ? '' : '(独立配置)'}
              </label>
              <input
                type="password"
                value={(form as AgentConfig).api_key || ''}
                onChange={(e) => setForm({ ...form, api_key: e.target.value } as any)}
                placeholder="输入 API Key"
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                API Base URL
              </label>
              <input
                type="text"
                value={(form as AgentConfig).api_base || ''}
                onChange={(e) => setForm({ ...form, api_base: e.target.value } as any)}
                placeholder="可选，自定义 API 端点"
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
            </div>
          </>
        )}

        {/* 模型输入 */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            模型
          </label>
          <input
            type="text"
            value={form.model}
            onChange={(e) => setForm({ ...form, model: e.target.value })}
            placeholder="例如: anthropic/claude-sonnet-4-5"
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
          <p className="text-xs text-gray-500 mt-1">
            输入完整模型 ID，如: anthropic/claude-opus-4-5, openai/gpt-4o, glm-4-flash
          </p>
        </div>

        {/* Temperature */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Temperature: <span className="text-indigo-400">{form.temperature}</span>
          </label>
          <input
            type="range"
            min="0"
            max="1"
            step="0.1"
            value={form.temperature}
            onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
            className="w-full accent-indigo-500"
          />
          <p className="text-xs text-gray-500 mt-1">
            较低的值更确定，较高的值更有创造性
          </p>
        </div>

        {/* Max Tokens */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            最大 Token 数
          </label>
          <input
            type="number"
            value={form.max_tokens}
            onChange={(e) => setForm({ ...form, max_tokens: parseInt(e.target.value) })}
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        {/* Reasoning Effort */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            推理深度
          </label>
          <select
            value={form.reasoning_effort || ''}
            onChange={(e) => setForm({ ...form, reasoning_effort: e.target.value || null })}
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          >
            <option value="">默认</option>
            <option value="low">低</option>
            <option value="medium">中</option>
            <option value="high">高</option>
          </select>
        </div>

        {'workspace' in form && (
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              工作空间路径
            </label>
            <input
              type="text"
              value={form.workspace}
              onChange={(e) => setForm({ ...form, workspace: e.target.value })}
              className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            />
          </div>
        )}

        {/* 测试结果 */}
        {testResult && (
          <div className={`p-4 rounded-xl border ${
            testResult.success
              ? 'bg-green-500/10 border-green-500/30'
              : 'bg-red-500/10 border-red-500/30'
          }`}>
            <div className="flex items-center gap-3">
              {testResult.success ? (
                <>
                  <Check className="w-5 h-5 text-green-400" />
                  <span className="text-sm text-green-300">{testResult.message}</span>
                </>
              ) : (
                <>
                  <X className="w-5 h-5 text-red-400" />
                  <span className="text-sm text-red-300">{testResult.error}</span>
                </>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="mt-8 flex justify-end gap-3">
        <button
          type="button"
          onClick={handleTest}
          disabled={isTesting}
          className="flex items-center gap-2 px-5 py-2.5 bg-slate-700/50 border border-white/10 rounded-xl text-sm font-medium hover:bg-slate-700 disabled:opacity-50 transition"
        >
          {isTesting ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <span>🧪</span>
          )}
          {isTesting ? '测试中...' : '测试连接'}
        </button>
        <button
          type="submit"
          disabled={isSaving}
          className="flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-xl hover:shadow-lg hover:shadow-indigo-500/20 transition disabled:opacity-50"
        >
          {isSaving ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <Save className="w-4 h-4" />
          )}
          保存配置
        </button>
      </div>
    </form>
  )
}

// Provider 配置表单组件
function ProviderConfigForm({
  providerName,
  config,
  onSave,
  isSaving,
  onVerified
}: {
  providerName: string
  config: ProviderConfig
  onSave: (config: { api_key?: string; api_base?: string }) => void
  isSaving: boolean
  onVerified?: (provider: string, verified: boolean) => void
}) {
  const [apiKey, setApiKey] = useState('')
  const [apiBase, setApiBase] = useState(config.api_base || '')
  const [testModel, setTestModel] = useState('')
  const [testResult, setTestResult] = useState<{ success: boolean; message?: string; error?: string } | null>(null)
  const [isTesting, setIsTesting] = useState(false)

  // 同步 config 变化（切换 provider 或重新加载时）
  useEffect(() => {
    setApiBase(config.api_base || '')
    setTestResult(null)
  }, [config.api_base, providerName])

  // 测试连接
  const handleTest = async () => {
    setIsTesting(true)
    setTestResult(null)
    try {
      const res = await fetch(`/api/v1/config/providers/${providerName}/test`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ model: testModel || undefined }),
      })
      const data = await res.json()
      setTestResult(data)
      // 通知父组件验证状态
      if (onVerified) {
        onVerified(providerName, data.success)
      }
    } catch (e) {
      setTestResult({ success: false, error: '请求失败' })
      if (onVerified) {
        onVerified(providerName, false)
      }
    } finally {
      setIsTesting(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const updates: { api_key?: string; api_base?: string } = {}
    // API Key: 只要有输入就保存
    if (apiKey) updates.api_key = apiKey
    // API Base: 总是保存当前值（包括空值，表示使用默认）
    if (apiBase) updates.api_base = apiBase
    onSave(updates)
    setTestResult(null) // 保存后清除测试结果
    if (onVerified) {
      onVerified(providerName, false) // 保存后重置验证状态
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
      <h2 className="text-lg font-semibold mb-6">{PROVIDER_LABELS[providerName]}</h2>

      <div className="space-y-6">
        {/* API Key */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            API Key
          </label>
          {config.api_key_set && (
            <div className="flex items-center gap-2 mb-2">
              <div className="flex-1 px-4 py-2.5 bg-slate-900/50 rounded-xl text-gray-400 font-mono text-sm">
                {config.api_key_masked}
              </div>
              {testResult?.success && (
                <span className="text-xs text-green-400 font-medium flex items-center gap-1 bg-green-500/10 px-2 py-1 rounded-lg">
                  <Check className="w-3.5 h-3.5" /> 验证通过
                </span>
              )}
            </div>
          )}
          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={config.api_key_set ? '输入新密钥以更新' : '输入 API Key'}
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
          <p className="text-xs text-gray-500 mt-1">
            API Key 存储在 Redis 中，重启后需要重新配置
          </p>
        </div>

        {/* API Base */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            API Base URL
          </label>
          <input
            type="text"
            value={apiBase}
            onChange={(e) => setApiBase(e.target.value)}
            placeholder="可选，自定义 API 端点"
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        {/* 测试模型 */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            测试模型 <span className="text-gray-500">(可选)</span>
          </label>
          <input
            type="text"
            value={testModel}
            onChange={(e) => setTestModel(e.target.value)}
            placeholder="例如: gpt-4o, glm-4-flash, qwen-turbo"
            className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
          <p className="text-xs text-gray-500 mt-1">
            指定测试时使用的模型，留空则使用默认模型
          </p>
        </div>

        {/* 测试结果 */}
        {testResult && (
          <div className={`p-4 rounded-xl border ${
            testResult.success
              ? 'bg-green-500/10 border-green-500/30'
              : 'bg-red-500/10 border-red-500/30'
          }`}>
            <div className="flex items-center gap-3">
              {testResult.success ? (
                <>
                  <Check className="w-5 h-5 text-green-400" />
                  <span className="text-sm text-green-300">{testResult.message}</span>
                </>
              ) : (
                <>
                  <X className="w-5 h-5 text-red-400" />
                  <span className="text-sm text-red-300">{testResult.error}</span>
                </>
              )}
            </div>
          </div>
        )}

        {/* 状态指示 */}
        <div className="p-4 bg-slate-900/30 rounded-xl border border-white/5">
          <div className="flex items-center gap-3">
            <div className={`w-3 h-3 rounded-full ${
              testResult?.success ? 'bg-green-500 shadow-lg shadow-green-500/50' :
              config.api_key_set ? 'bg-yellow-500 shadow-lg shadow-yellow-500/50' : 'bg-gray-600'
            }`} />
            <span className="text-sm text-gray-400">
              {testResult?.success ? '✅ 已验证，配置有效' :
               config.api_key_set ? '⚠️ 已配置，请测试验证' : '⭕ 未配置，请输入 API Key'}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-8 flex justify-end gap-3">
        <button
          type="button"
          onClick={handleTest}
          disabled={isTesting || (!config.api_key_set && !apiKey)}
          className="flex items-center gap-2 px-5 py-2.5 bg-slate-700/50 border border-white/10 rounded-xl text-sm font-medium hover:bg-slate-700 disabled:opacity-50 transition"
        >
          {isTesting ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <span>🧪</span>
          )}
          {isTesting ? '测试中...' : '测试连接'}
        </button>
        <button
          type="submit"
          disabled={isSaving || (!apiKey && apiBase === config.api_base)}
          className="flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-xl hover:shadow-lg hover:shadow-indigo-500/20 transition disabled:opacity-50"
        >
          {isSaving ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <Save className="w-4 h-4" />
          )}
          保存配置
        </button>
      </div>
    </form>
  )
}

// Agent 端点配置组件
function AgentEndpointsConfig() {
  const queryClient = useQueryClient()
  const [endpoints, setEndpoints] = useState<Record<string, string>>({
    architect: 'http://localhost:8001',
    backend: 'http://localhost:8002',
    frontend: 'http://localhost:8003',
    tester: 'http://localhost:8004',
  })

  // 获取端点配置
  const { data, isLoading } = useQuery<{
    endpoints: Record<string, string>
  }>({
    queryKey: ['agent-endpoints'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/agent-endpoints')
      if (!res.ok) throw new Error('Failed to fetch endpoints')
      return res.json()
    },
  })

  // 更新端点配置
  const updateEndpoints = useMutation({
    mutationFn: async (data: Record<string, string>) => {
      const res = await fetch('/api/v1/config/agent-endpoints', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      })
      if (!res.ok) throw new Error('Failed to update endpoints')
      return res.json()
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agent-endpoints'] })
    },
  })

  // 同步数据
  useEffect(() => {
    if (data?.endpoints) {
      setEndpoints(data.endpoints)
    }
  }, [data])

  const handleSave = () => {
    updateEndpoints.mutate(endpoints)
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64 bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5">
        <RefreshCw className="w-8 h-8 animate-spin text-gray-500" />
      </div>
    )
  }

  return (
    <div className="max-w-2xl">
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-2">Agent 端点配置</h2>
        <p className="text-sm text-gray-500 mb-6">
          配置各个 Agent 服务的访问地址。修改后需要重启相关服务才能生效。
        </p>

        <div className="space-y-4">
          {Object.entries(endpoints).map(([name, url]) => (
            <div key={name}>
              <label className="block text-sm font-medium text-gray-300 mb-2 flex items-center gap-2">
                <span>{AGENT_ICONS[name]}</span>
                <span>{AGENT_LABELS[name] || name}</span>
              </label>
              <input
                type="text"
                value={url}
                onChange={(e) => setEndpoints({ ...endpoints, [name]: e.target.value })}
                placeholder="http://host:port"
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 font-mono text-sm"
              />
            </div>
          ))}
        </div>

        <div className="mt-6 flex justify-end">
          <button
            onClick={handleSave}
            disabled={updateEndpoints.isPending}
            className="flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-xl hover:shadow-lg hover:shadow-indigo-500/20 transition disabled:opacity-50"
          >
            {updateEndpoints.isPending ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <Save className="w-4 h-4" />
            )}
            保存配置
          </button>
        </div>
      </div>
    </div>
  )
}

// Git 配置表单组件
function GitConfigForm({
  config,
  onSave,
  isSaving
}: {
  config: GitConfig
  onSave: (data: { token?: string; project_id?: string; repository?: string }) => void
  isSaving: boolean
}) {
  const [token, setToken] = useState('')
  const [repository, setRepository] = useState(config.repository || '')
  const [projectId, setProjectId] = useState(config.project_id || '')
  const [testResult, setTestResult] = useState<{ success: boolean; user?: GitUser; error?: string } | null>(null)

  // 获取仓库列表
  const { data: reposData, isLoading: loadingRepos } = useQuery<{
    repos: GitRepo[]
    error?: string
  }>({
    queryKey: ['git-repos'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/git/repos')
      if (!res.ok) throw new Error('Failed to fetch repos')
      return res.json()
    },
    enabled: config.token_set
  })

  // 获取项目列表
  const { data: projectsData, isLoading: loadingProjects } = useQuery<{
    projects: GitProject[]
    error?: string
  }>({
    queryKey: ['git-projects'],
    queryFn: async () => {
      const res = await fetch('/api/v1/config/git/projects')
      if (!res.ok) throw new Error('Failed to fetch projects')
      return res.json()
    },
    enabled: config.token_set && !!config.repository
  })

  // 测试连接
  const testConnection = async () => {
    try {
      const res = await fetch('/api/v1/config/git/test', {
        method: 'POST',
      })
      const data = await res.json()
      setTestResult(data)
    } catch (e) {
      setTestResult({ success: false, error: '连接失败' })
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const updates: { token?: string; repository?: string; project_id?: string } = {}
    if (token.trim()) updates.token = token.trim()
    if (repository.trim() !== config.repository) updates.repository = repository.trim()
    if (projectId.trim() !== config.project_id) updates.project_id = projectId.trim()
    onSave(updates)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* GitHub Token */}
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
          <span>🔐</span> GitHub 认证
        </h2>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Personal Access Token
            </label>
            {config.token_set && (
              <div className="flex items-center gap-2 mb-2">
                <div className="flex-1 px-4 py-2.5 bg-slate-900/50 rounded-xl text-gray-400 font-mono text-sm">
                  {config.token_masked}
                </div>
                <span className="text-xs text-green-400 font-medium flex items-center gap-1">
                  <Check className="w-3 h-3" /> 已配置
                </span>
              </div>
            )}
            <input
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder={config.token_set ? '输入新 Token 以更新' : 'ghp_xxxx 或 github_pat_xxxx'}
              className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            />
            <p className="text-xs text-gray-500 mt-1">
              需要 <code className="bg-slate-700/50 px-1.5 py-0.5 rounded text-indigo-300">repo</code> 和{' '}
              <code className="bg-slate-700/50 px-1.5 py-0.5 rounded text-indigo-300">project</code> 权限
            </p>
          </div>

          {/* 测试连接 */}
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={testConnection}
              disabled={!config.token_set && !token}
              className="px-4 py-2 bg-slate-700/50 border border-white/10 rounded-xl text-sm font-medium hover:bg-slate-700 disabled:opacity-50 transition"
            >
              测试连接
            </button>

            {testResult && (
              <div className={`flex items-center gap-2 text-sm ${
                testResult.success ? 'text-green-400' : 'text-red-400'
              }`}>
                {testResult.success ? (
                  <>
                    <Check className="w-4 h-4" />
                    已登录为 <strong>{testResult.user?.login}</strong>
                    {testResult.user?.avatar_url && (
                      <img src={testResult.user.avatar_url} alt="" className="w-5 h-5 rounded-full" />
                    )}
                  </>
                ) : (
                  <>
                    <X className="w-4 h-4" />
                    {testResult.error}
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Repository */}
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
          <span>📁</span> 仓库设置
        </h2>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              关联仓库
            </label>
            {reposData?.repos && reposData.repos.length > 0 ? (
              <select
                value={repository}
                onChange={(e) => setRepository(e.target.value)}
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              >
                <option value="">选择仓库</option>
                {reposData.repos.map(repo => (
                  <option key={repo.id} value={repo.name}>
                    {repo.name}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={repository}
                onChange={(e) => setRepository(e.target.value)}
                placeholder="owner/repo"
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
            )}
            {loadingRepos && (
              <p className="text-xs text-gray-500 mt-1">
                <RefreshCw className="w-3 h-3 inline animate-spin" /> 正在加载仓库列表...
              </p>
            )}
            {reposData?.error && (
              <p className="text-xs text-red-400 mt-1">{reposData.error}</p>
            )}
          </div>

          {repository && (
            <a
              href={`https://github.com/${repository}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-sm text-indigo-400 hover:text-indigo-300 transition"
            >
              <ExternalLink className="w-4 h-4" />
              在 GitHub 查看
            </a>
          )}
        </div>
      </div>

      {/* Project */}
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
          <span>📋</span> GitHub Projects
        </h2>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              关联项目
            </label>
            {projectsData?.projects && projectsData.projects.length > 0 ? (
              <select
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              >
                <option value="">选择项目</option>
                {projectsData.projects.map(project => (
                  <option key={project.id} value={project.id}>
                    #{project.number} {project.title}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                placeholder="PVT_xxxx 或项目编号"
                className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
            )}
            {loadingProjects && (
              <p className="text-xs text-gray-500 mt-1">
                <RefreshCw className="w-3 h-3 inline animate-spin" /> 正在加载项目列表...
              </p>
            )}
            {projectsData?.error && (
              <p className="text-xs text-red-400 mt-1">{projectsData.error}</p>
            )}
            {!config.token_set && (
              <p className="text-xs text-gray-500 mt-1">
                请先配置 GitHub Token 以获取项目列表
              </p>
            )}
            {!repository && (
              <p className="text-xs text-gray-500 mt-1">
                请先选择仓库以获取关联的项目
              </p>
            )}
          </div>

          {projectId && projectsData?.projects && (
            <a
              href={projectsData.projects.find(p => p.id === projectId)?.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-sm text-indigo-400 hover:text-indigo-300 transition"
            >
              <ExternalLink className="w-4 h-4" />
              在 GitHub 查看
            </a>
          )}
        </div>
      </div>

      {/* Save Button */}
      <div className="flex justify-end">
        <button
          type="submit"
          disabled={isSaving}
          className="flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-xl hover:shadow-lg hover:shadow-indigo-500/20 transition disabled:opacity-50"
        >
          {isSaving ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <Save className="w-4 h-4" />
          )}
          保存配置
        </button>
      </div>
    </form>
  )
}

// Webhook 配置表单组件
function WebhookConfigForm({
  config,
  events,
  loadingEvents,
  onSave,
  isSaving
}: {
  config: WebhookConfig
  events: WebhookEvent[]
  loadingEvents: boolean
  onSave: (data: { secret?: string; enabled?: boolean }) => void
  isSaving: boolean
}) {
  const [secret, setSecret] = useState('')
  const [enabled, setEnabled] = useState(config.enabled)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const updates: { secret?: string; enabled?: boolean } = {}
    if (secret.trim()) updates.secret = secret.trim()
    if (enabled !== config.enabled) updates.enabled = enabled
    onSave(updates)
  }

  // 生成 webhook URL
  const webhookUrl = typeof window !== 'undefined'
    ? `${window.location.origin}/api/v1/webhook/github`
    : '/api/v1/webhook/github'

  const copyWebhookUrl = () => {
    navigator.clipboard.writeText(webhookUrl)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Webhook URL */}
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
          <span>🔗</span> Webhook URL
        </h2>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              GitHub Webhook 端点
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={webhookUrl}
                readOnly
                className="flex-1 bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white font-mono text-sm"
              />
              <button
                type="button"
                onClick={copyWebhookUrl}
                className="px-4 py-2 bg-slate-700/50 border border-white/10 rounded-xl text-sm font-medium hover:bg-slate-700 transition"
              >
                复制
              </button>
            </div>
            <p className="text-xs text-gray-500 mt-2">
              在 GitHub 仓库的 Settings → Webhooks 中添加此 URL
            </p>
          </div>

          {/* 启用状态 */}
          <div className="flex items-center justify-between p-4 bg-slate-900/30 rounded-xl border border-white/5">
            <div>
              <div className="font-medium text-sm">启用 Webhook</div>
              <div className="text-xs text-gray-500 mt-0.5">
                接收 GitHub 推送事件后自动创建任务
              </div>
            </div>
            <button
              type="button"
              onClick={() => setEnabled(!enabled)}
              className={`relative w-12 h-6 rounded-full transition-colors ${
                enabled ? 'bg-indigo-500' : 'bg-slate-700'
              }`}
            >
              <div className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
                enabled ? 'left-7' : 'left-1'
              }`} />
            </button>
          </div>
        </div>
      </div>

      {/* Webhook Secret */}
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
          <span>🔐</span> Webhook Secret
        </h2>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Secret (用于签名验证)
            </label>
            {config.secret_set && (
              <div className="flex items-center gap-2 mb-2">
                <div className="flex-1 px-4 py-2.5 bg-slate-900/50 rounded-xl text-gray-400 font-mono text-sm">
                  {config.secret_masked}
                </div>
                <span className="text-xs text-green-400 font-medium flex items-center gap-1">
                  <Check className="w-3 h-3" /> 已配置
                </span>
              </div>
            )}
            <input
              type="password"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
              placeholder={config.secret_set ? '输入新 Secret 以更新' : '输入 Webhook Secret'}
              className="w-full bg-slate-900/50 border border-white/10 rounded-xl px-4 py-2.5 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
            />
            <p className="text-xs text-gray-500 mt-1">
              在 GitHub Webhook 设置中配置相同的 Secret 用于验证请求来源
            </p>
          </div>
        </div>
      </div>

      {/* Recent Events */}
      <div className="bg-slate-800/50 backdrop-blur-xl rounded-2xl border border-white/5 p-6">
        <h2 className="text-lg font-semibold mb-6 flex items-center gap-2">
          <span>📋</span> 最近事件
        </h2>

        {loadingEvents ? (
          <div className="flex items-center justify-center h-24">
            <RefreshCw className="w-6 h-6 animate-spin text-gray-500" />
          </div>
        ) : events.length > 0 ? (
          <div className="space-y-2">
            {events.map(event => (
              <div key={event.id} className="flex items-center justify-between p-3 bg-slate-900/30 rounded-lg border border-white/5">
                <div className="flex items-center gap-3">
                  <span className={`w-2 h-2 rounded-full ${event.processed ? 'bg-green-500' : 'bg-yellow-500'}`} />
                  <div>
                    <div className="text-sm font-medium">{event.event_type}</div>
                    <div className="text-xs text-gray-500">
                      {event.repository} • {event.sender} • {new Date(event.timestamp).toLocaleString('zh-CN')}
                    </div>
                  </div>
                </div>
                <span className="text-xs text-gray-500">
                  {event.processed ? '已处理' : '待处理'}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-500">
            <p className="text-sm">暂无事件记录</p>
            <p className="text-xs mt-1">配置 Webhook 后，GitHub 推送的事件将显示在这里</p>
          </div>
        )}
      </div>

      {/* Save Button */}
      <div className="flex justify-end">
        <button
          type="submit"
          disabled={isSaving}
          className="flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-xl hover:shadow-lg hover:shadow-indigo-500/20 transition disabled:opacity-50"
        >
          {isSaving ? (
            <RefreshCw className="w-4 h-4 animate-spin" />
          ) : (
            <Save className="w-4 h-4" />
          )}
          保存配置
        </button>
      </div>
    </form>
  )
}