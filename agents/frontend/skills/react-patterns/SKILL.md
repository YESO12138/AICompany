---
description: "React 组件设计和最佳实践"
nanobot:
  always: true
---

# React Patterns

## 组件设计原则

### 组件分类
```tsx
// 展示组件（纯 UI）
interface ButtonProps {
  variant: 'primary' | 'secondary';
  children: React.ReactNode;
  onClick?: () => void;
}

export const Button: React.FC<ButtonProps> = ({
  variant,
  children,
  onClick
}) => (
  <button
    className={`btn btn-${variant}`}
    onClick={onClick}
  >
    {children}
  </button>
);

// 容器组件（业务逻辑）
export const UserListContainer: React.FC = () => {
  const { data, isLoading } = useQuery(['users'], fetchUsers);

  if (isLoading) return <LoadingSpinner />;
  return <UserList users={data} />;
};
```

### 组件结构
```
components/
├── Button/
│   ├── index.tsx        # 组件导出
│   ├── Button.tsx       # 组件实现
│   ├── Button.test.tsx  # 测试文件
│   ├── Button.module.css # 样式
│   └── types.ts         # 类型定义
```

## 状态管理

### 本地状态
```tsx
// 简单状态
const [isOpen, setIsOpen] = useState(false);

// 复杂状态（useReducer）
interface State {
  loading: boolean;
  data: User[] | null;
  error: string | null;
}

type Action =
  | { type: 'FETCH_START' }
  | { type: 'FETCH_SUCCESS'; payload: User[] }
  | { type: 'FETCH_ERROR'; payload: string };

const reducer = (state: State, action: Action): State => {
  switch (action.type) {
    case 'FETCH_START':
      return { ...state, loading: true, error: null };
    case 'FETCH_SUCCESS':
      return { loading: false, data: action.payload, error: null };
    case 'FETCH_ERROR':
      return { loading: false, data: null, error: action.payload };
    default:
      return state;
  }
};
```

### 全局状态（Zustand）
```tsx
interface UserStore {
  user: User | null;
  setUser: (user: User) => void;
  logout: () => void;
}

const useUserStore = create<UserStore>((set) => ({
  user: null,
  setUser: (user) => set({ user }),
  logout: () => set({ user: null }),
}));

// 使用
const { user, setUser } = useUserStore();
```

## 性能优化

### React.memo
```tsx
// 只有 props 变化时才重新渲染
const ExpensiveComponent = React.memo<Props>(({ data }) => {
  return <div>{/* 复杂渲染 */}</div>;
});

// 自定义比较函数
const MemoizedList = React.memo(
  ItemList,
  (prevProps, nextProps) => prevProps.items.length === nextProps.items.length
);
```

### useMemo & useCallback
```tsx
// 缓存计算结果
const sortedItems = useMemo(
  () => items.sort((a, b) => a.name.localeCompare(b.name)),
  [items]
);

// 缓存回调函数
const handleSubmit = useCallback(
  (data: FormData) => {
    submitForm(data);
  },
  [submitForm]
);
```

### 懒加载
```tsx
// 组件懒加载
const HeavyComponent = React.lazy(() => import('./HeavyComponent'));

// 使用
<Suspense fallback={<Loading />}>
  <HeavyComponent />
</Suspense>
```

## Hooks 最佳实践

### 自定义 Hook
```tsx
// 数据获取 Hook
function useFetch<T>(url: string) {
  const [state, setState] = useState<{
    data: T | null;
    loading: boolean;
    error: Error | null;
  }>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    const controller = new AbortController();

    fetch(url, { signal: controller.signal })
      .then((res) => res.json())
      .then((data) => setState({ data, loading: false, error: null }))
      .catch((error) => {
        if (error.name !== 'AbortError') {
          setState({ data: null, loading: false, error });
        }
      });

    return () => controller.abort();
  }, [url]);

  return state;
}
```

### Hooks 规则
```tsx
// ✅ 正确：在组件顶层调用
function Component() {
  const [state, setState] = useState();
  const data = useCustomHook();
}

// ❌ 错误：在条件中调用
function Component({ isEnabled }) {
  if (isEnabled) {
    const [state, setState] = useState(); // 错误！
  }
}
```

## 错误边界

```tsx
interface Props {
  children: React.ReactNode;
  fallback: React.ReactNode;
}

interface State {
  hasError: boolean;
}

class ErrorBoundary extends React.Component<Props, State> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    logError(error, info);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}
```