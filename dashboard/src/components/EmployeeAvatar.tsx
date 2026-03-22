import { motion } from 'framer-motion'

interface EmployeeAvatarProps {
  name: string
  status: 'idle' | 'busy' | 'offline' | 'online'
  role: string
}

// 员工头像颜色
const avatarColors: Record<string, { bg: string; text: string; accessory: string }> = {
  architect: { bg: 'bg-purple-500', text: 'text-purple-600', accessory: 'bg-purple-300' },
  backend: { bg: 'bg-blue-500', text: 'text-blue-600', accessory: 'bg-blue-300' },
  frontend: { bg: 'bg-pink-500', text: 'text-pink-600', accessory: 'bg-pink-300' },
  tester: { bg: 'bg-green-500', text: 'text-green-600', accessory: 'bg-green-300' },
}

export default function EmployeeAvatar({ name, status, role }: EmployeeAvatarProps) {
  const colors = avatarColors[name] || avatarColors.architect

  return (
    <div className="relative flex flex-col items-center">
      {/* 桌子 */}
      <div className="w-32 h-3 bg-amber-700 rounded-t-sm shadow-md" />

      {/* 员工形象 */}
      <div className="relative -mt-1">
        {/* 身体/椅子 */}
        <div className="relative">
          {/* 椅子 */}
          <div className="absolute -bottom-2 left-1/2 -translate-x-1/2 w-20 h-6 bg-slate-600 rounded-t-lg" />
          <div className="absolute -bottom-6 left-1/2 -translate-x-1/2 w-22 h-4 bg-slate-500 rounded-b-lg" />

          {/* 身体 */}
          <motion.div
            className={`w-20 h-24 ${colors.bg} rounded-t-3xl relative`}
            animate={status === 'busy' ? { y: [0, -2, 0] } : status === 'offline' ? { rotate: 15 } : {}}
            transition={{ duration: 0.5, repeat: status === 'busy' ? Infinity : 0 }}
          >
            {/* 头 */}
            <motion.div
              className={`absolute -top-10 left-1/2 -translate-x-1/2 w-14 h-14 bg-amber-200 rounded-full`}
              animate={status === 'idle' ? { rotate: [-5, 5, -5] } : status === 'offline' ? { rotate: 20, y: 5 } : {}}
              transition={{ duration: 2, repeat: Infinity }}
            >
              {/* 眼睛 */}
              {status === 'offline' ? (
                // X X 眼睛
                <div className="absolute top-4 left-2 right-2 flex justify-between">
                  <span className="text-xs">✕</span>
                  <span className="text-xs">✕</span>
                </div>
              ) : (
                // 正常眼睛
                <div className="absolute top-4 left-2 right-2 flex justify-between">
                  <motion.div
                    className="w-2 h-2 bg-slate-800 rounded-full"
                    animate={status === 'busy' ? { y: [0, -1, 0] } : {}}
                    transition={{ duration: 0.3, repeat: Infinity }}
                  />
                  <motion.div
                    className="w-2 h-2 bg-slate-800 rounded-full"
                    animate={status === 'busy' ? { y: [0, -1, 0] } : {}}
                    transition={{ duration: 0.3, repeat: Infinity }}
                  />
                </div>
              )}

              {/* 嘴巴 */}
              <div className={`absolute bottom-3 left-1/2 -translate-x-1/2 ${
                status === 'idle' ? 'w-3 h-1.5 bg-rose-400 rounded-full' :
                status === 'busy' ? 'w-2 h-2 bg-rose-400 rounded-full' :
                status === 'offline' ? 'w-3 h-0.5 bg-rose-400 rounded-full' :
                'w-2 h-1 bg-rose-400 rounded-full'
              }`} />
            </motion.div>

            {/* 手臂和物品 */}
            {status === 'idle' && (
              <>
                {/* 咖啡杯 */}
                <motion.div
                  className="absolute -right-4 top-8"
                  animate={{ rotate: [-5, 5, -5] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                >
                  <div className="w-6 h-8 bg-white rounded-b-lg shadow-sm relative">
                    <div className="absolute top-1 left-1 right-1 h-2 bg-amber-800 rounded" />
                    {/* 蒸汽 */}
                    <motion.div
                      className="absolute -top-3 left-1/2 -translate-x-1/2 text-xs text-slate-400"
                      animate={{ y: [-2, -6, -2], opacity: [0.5, 1, 0.5] }}
                      transition={{ duration: 2, repeat: Infinity }}
                    >
                      ~
                    </motion.div>
                  </div>
                </motion.div>
                {/* 左手托腮 */}
                <div className="absolute left-0 top-4 w-4 h-12 bg-amber-200 rounded-full transform rotate-45" />
              </>
            )}

            {status === 'busy' && (
              <>
                {/* 键盘 */}
                <div className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-16 h-3 bg-slate-700 rounded-sm">
                  <div className="flex justify-center gap-0.5 pt-0.5">
                    {[...Array(8)].map((_, i) => (
                      <motion.div
                        key={i}
                        className="w-1 h-1 bg-slate-500 rounded-sm"
                        animate={{ y: [0, -1, 0] }}
                        transition={{ duration: 0.1, repeat: Infinity, delay: i * 0.05 }}
                      />
                    ))}
                  </div>
                </div>
                {/* 双手 */}
                <motion.div
                  className="absolute left-0 top-12 w-3 h-8 bg-amber-200 rounded-full"
                  animate={{ y: [0, -1, 0] }}
                  transition={{ duration: 0.15, repeat: Infinity }}
                />
                <motion.div
                  className="absolute right-0 top-12 w-3 h-8 bg-amber-200 rounded-full"
                  animate={{ y: [0, -1, 0] }}
                  transition={{ duration: 0.15, repeat: Infinity, delay: 0.075 }}
                />
              </>
            )}

            {status === 'offline' && (
              <>
                {/* 摊倒的手 */}
                <div className="absolute left-2 top-16 w-4 h-10 bg-amber-200 rounded-full transform rotate-45" />
                <div className="absolute right-2 top-16 w-4 h-10 bg-amber-200 rounded-full transform -rotate-45" />
                {/* 汗滴 */}
                <motion.div
                  className="absolute -right-6 top-4 text-blue-400 text-lg"
                  animate={{ y: [0, 3, 0], opacity: [1, 0, 1] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                >
                  💧
                </motion.div>
              </>
            )}

            {status === 'online' && (
              <>
                {/* 正常坐姿 */}
                <div className="absolute left-0 top-10 w-3 h-10 bg-amber-200 rounded-full" />
                <div className="absolute right-0 top-10 w-3 h-10 bg-amber-200 rounded-full" />
              </>
            )}
          </motion.div>
        </div>
      </div>

      {/* 状态气泡 */}
      <motion.div
        className={`absolute -top-16 left-1/2 -translate-x-1/2 px-3 py-1 rounded-full text-xs font-medium shadow-md whitespace-nowrap ${
          status === 'idle' ? 'bg-green-100 text-green-700' :
          status === 'busy' ? 'bg-yellow-100 text-yellow-700' :
          status === 'offline' ? 'bg-red-100 text-red-700' :
          'bg-blue-100 text-blue-700'
        }`}
        animate={{ y: [0, -3, 0] }}
        transition={{ duration: 2, repeat: Infinity }}
      >
        {status === 'idle' && '☕ 休息中...'}
        {status === 'busy' && '⌨️ 努力工作中...'}
        {status === 'offline' && '😵 离线'}
        {status === 'online' && '✨ 准备就绪'}
      </motion.div>

      {/* 角色名称 */}
      <div className="mt-8 text-center">
        <div className={`font-semibold ${colors.text}`}>{role}</div>
        <div className="text-xs text-slate-500">{name}</div>
      </div>
    </div>
  )
}