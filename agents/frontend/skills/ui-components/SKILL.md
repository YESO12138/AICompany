---
description: "UI 组件设计系统和模式"
nanobot:
  always: true
---

# UI Components

## 设计系统原则

### 原子设计
```
Atoms（原子）    → Button, Input, Icon
Molecules（分子） → SearchBar, FormField, CardHeader
Organisms（有机体）→ Header, Form, DataTable
Templates（模板）  → PageLayout, DashboardLayout
Pages（页面）     → HomePage, UserPage
```

### 组件 API 设计
```tsx
// 一致性原则
interface InputProps {
  // 状态
  value?: string;
  defaultValue?: string;
  onChange?: (value: string) => void;

  // 外观
  size?: 'sm' | 'md' | 'lg';
  variant?: 'outlined' | 'filled';
  status?: 'default' | 'error' | 'success';

  // 功能
  disabled?: boolean;
  readOnly?: boolean;
  required?: boolean;

  // 扩展
  className?: string;
  style?: React.CSSProperties;
  'aria-label'?: string;
}
```

## 常用组件模式

### 布局组件
```tsx
// Flex 布局
interface FlexProps {
  direction?: 'row' | 'column';
  justify?: 'start' | 'center' | 'end' | 'between';
  align?: 'start' | 'center' | 'end' | 'stretch';
  gap?: number | string;
  wrap?: boolean;
}

export const Flex: React.FC<FlexProps> = ({
  direction = 'row',
  justify = 'start',
  align = 'center',
  gap = 0,
  wrap = false,
  children,
  ...props
}) => (
  <div
    style={{
      display: 'flex',
      flexDirection: direction,
      justifyContent: justifyMap[justify],
      alignItems: alignMap[align],
      gap: typeof gap === 'number' ? `${gap}px` : gap,
      flexWrap: wrap ? 'wrap' : 'nowrap',
    }}
    {...props}
  >
    {children}
  </div>
);

// Grid 布局
interface GridProps {
  columns: number | string;
  gap?: number;
  responsive?: Record<string, number>;
}

export const Grid: React.FC<GridProps> = ({
  columns,
  gap = 16,
  children,
}) => (
  <div
    style={{
      display: 'grid',
      gridTemplateColumns:
        typeof columns === 'number'
          ? `repeat(${columns}, 1fr)`
          : columns,
      gap: `${gap}px`,
    }}
  >
    {children}
  </div>
);
```

### 表单组件
```tsx
// 受控输入
interface TextFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  error?: string;
  helperText?: string;
}

export const TextField: React.FC<TextFieldProps> = ({
  label,
  value,
  onChange,
  error,
  helperText,
  ...inputProps
}) => (
  <div className="text-field">
    <label className="text-field-label">{label}</label>
    <input
      className={`text-field-input ${error ? 'error' : ''}`}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      {...inputProps}
    />
    {(error || helperText) && (
      <span className={`text-field-helper ${error ? 'error' : ''}`}>
        {error || helperText}
      </span>
    )}
  </div>
);

// Select 组件
interface SelectOption {
  value: string;
  label: string;
}

interface SelectProps {
  options: SelectOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}

export const Select: React.FC<SelectProps> = ({
  options,
  value,
  onChange,
  placeholder = '请选择',
}) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="select-wrapper">
      <button
        className="select-trigger"
        onClick={() => setIsOpen(!isOpen)}
      >
        {options.find(o => o.value === value)?.label || placeholder}
      </button>
      {isOpen && (
        <ul className="select-dropdown">
          {options.map((option) => (
            <li
              key={option.value}
              className={`select-option ${option.value === value ? 'selected' : ''}`}
              onClick={() => {
                onChange(option.value);
                setIsOpen(false);
              }}
            >
              {option.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
```

### 反馈组件
```tsx
// Toast 通知
interface ToastProps {
  message: string;
  type: 'success' | 'error' | 'warning' | 'info';
  duration?: number;
  onClose: () => void;
}

export const Toast: React.FC<ToastProps> = ({
  message,
  type,
  duration = 3000,
  onClose,
}) => {
  useEffect(() => {
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [duration, onClose]);

  return (
    <div className={`toast toast-${type}`} role="alert">
      <span className="toast-message">{message}</span>
      <button className="toast-close" onClick={onClose}>×</button>
    </div>
  );
};

// Modal 对话框
interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
}

export const Modal: React.FC<ModalProps> = ({
  isOpen,
  onClose,
  title,
  children,
  footer,
}) => {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-content"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
      >
        <header className="modal-header">
          <h2>{title}</h2>
          <button className="modal-close" onClick={onClose}>×</button>
        </header>
        <div className="modal-body">{children}</div>
        {footer && <footer className="modal-footer">{footer}</footer>}
      </div>
    </div>
  );
};
```

## 响应式设计

### 断点系统
```tsx
// 断点定义
export const breakpoints = {
  sm: '640px',
  md: '768px',
  lg: '1024px',
  xl: '1280px',
  '2xl': '1536px',
};

// 响应式 Hook
function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(false);

  useEffect(() => {
    const media = window.matchMedia(query);
    setMatches(media.matches);

    const listener = (e: MediaQueryListEvent) => setMatches(e.matches);
    media.addEventListener('change', listener);
    return () => media.removeEventListener('change', listener);
  }, [query]);

  return matches;
}

// 使用
const isMobile = useMediaQuery(`(max-width: ${breakpoints.md})`);
```

### 响应式组件
```tsx
interface ResponsiveGridProps {
  columns: {
    base: number;
    sm?: number;
    md?: number;
    lg?: number;
    xl?: number;
  };
}

export const ResponsiveGrid: React.FC<ResponsiveGridProps> = ({
  columns,
  children,
}) => (
  <div className="grid">
    {children}
    <style jsx>{`
      .grid {
        display: grid;
        grid-template-columns: repeat(${columns.base}, 1fr);
      }
      @media (min-width: ${breakpoints.sm}) {
        .grid { grid-template-columns: repeat(${columns.sm || columns.base}, 1fr); }
      }
      @media (min-width: ${breakpoints.md}) {
        .grid { grid-template-columns: repeat(${columns.md || columns.sm || columns.base}, 1fr); }
      }
      @media (min-width: ${breakpoints.lg}) {
        .grid { grid-template-columns: repeat(${columns.lg || columns.md || columns.sm || columns.base}, 1fr); }
      }
    `}</style>
  </div>
);
```

## 无障碍（A11y）

### 键盘导航
```tsx
// 焦点管理
const Modal: React.FC<ModalProps> = ({ isOpen, onClose }) => {
  const modalRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (isOpen) {
      // 保存当前焦点
      const previouslyFocused = document.activeElement as HTMLElement;

      // 聚焦到 Modal
      modalRef.current?.focus();

      return () => {
        // 恢复焦点
        previouslyFocused?.focus();
      };
    }
  }, [isOpen]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') {
      onClose();
    }
  };

  return (
    <div
      ref={modalRef}
      tabIndex={-1}
      onKeyDown={handleKeyDown}
      role="dialog"
      aria-modal="true"
    >
      {/* ... */}
    </div>
  );
};
```

### ARIA 属性
```tsx
// 按钮
<button
  aria-label="关闭对话框"
  aria-pressed={isActive}
>
  <CloseIcon aria-hidden="true" />
</button>

// 表单
<input
  aria-label="搜索"
  aria-describedby="search-hint"
/>
<span id="search-hint">输入关键词搜索</span>

// 列表
<ul role="listbox" aria-label="选项列表">
  <li role="option" aria-selected={selected}>选项1</li>
</ul>
```