# 模块化单体架构

## 架构模式

单一进程，按业务竖切模块，每个模块按整洁架构分层。

## 目录结构

```
backend/
├── core/                       # 进程底座
└── modules/                    # 业务模块
    ├── shared.py              # 跨模块调用入口
    └── <module>/
        ├── public.py
        ├── presentation/
        ├── application/
        ├── domain/
        └── infrastructure/
```

## 关键约束

### 模块内调用
```
presentation → application → domain / infrastructure
```

### 跨模块调用
```
A.application → shared → B.public → B.domain/infrastructure
```

禁止直接导入其他模块内部。

### public.py 规范
- 只提供只读查询为主
- 不调用其他模块的 public
- 不包含复杂业务逻辑

详见: [完整文档](https://example.com)
