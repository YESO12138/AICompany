import { Link, useLocation, Outlet } from 'react-router-dom'
import { useState, useEffect } from 'react'
import {
  LayoutDashboard,
  ListTodo,
  Users,
  FileText,
  Bot,
  Settings,
  Menu,
  X,
  ScrollText,
} from 'lucide-react'

const navigation = [
  { name: '仪表盘', href: '/', icon: LayoutDashboard },
  { name: '任务列表', href: '/tasks', icon: ListTodo },
  { name: 'Agent 状态', href: '/agents', icon: Bot },
  { name: '需求提交', href: '/requirements', icon: FileText },
  { name: '工作日志', href: '/logs', icon: ScrollText },
  { name: '系统设置', href: '/settings', icon: Settings },
]

export default function Layout() {
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(true)

  // 仪表盘页面默认隐藏侧边栏
  useEffect(() => {
    if (location.pathname === '/') {
      setSidebarOpen(false)
    }
  }, [location.pathname])

  return (
    <div className="min-h-screen flex relative">
      {/* 移动端遮罩 */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* 切换按钮 - 侧边栏隐藏时显示 */}
      <button
        onClick={() => setSidebarOpen(!sidebarOpen)}
        className={`fixed top-4 z-50 p-2 rounded-lg bg-slate-800 text-white shadow-lg hover:bg-slate-700 transition-all duration-300 ${
          sidebarOpen ? 'left-56' : 'left-4'
        }`}
      >
        {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
      </button>

      {/* 侧边栏 */}
      <aside
        className={`fixed lg:relative z-40 h-screen w-56 bg-slate-900 text-white flex flex-col transition-transform duration-300 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:-translate-x-full'
        }`}
      >
        <div className="p-5 border-b border-slate-700">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-primary-500 rounded-lg flex items-center justify-center">
              <Users className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-bold text-base">AI Company</h1>
              <p className="text-[10px] text-slate-400">Multi-Agent System</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 overflow-y-auto">
          <ul className="space-y-1">
            {navigation.map((item) => {
              const isActive = location.pathname === item.href
              return (
                <li key={item.name}>
                  <Link
                    to={item.href}
                    onClick={() => window.innerWidth < 1024 && setSidebarOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors text-sm ${
                      isActive
                        ? 'bg-primary-600 text-white'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`}
                  >
                    <item.icon className="w-4 h-4" />
                    {item.name}
                  </Link>
                </li>
              )
            })}
          </ul>
        </nav>

        <div className="p-3 border-t border-slate-700">
          <div className="flex items-center gap-2">
            <div className="w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse" />
            <span className="text-xs text-slate-400">系统运行中</span>
          </div>
        </div>
      </aside>

      {/* 主内容区 */}
      <main className={`flex-1 overflow-auto transition-all duration-300 ${sidebarOpen ? 'lg:ml-0' : ''}`}>
        <Outlet />
      </main>
    </div>
  )
}