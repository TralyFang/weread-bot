# WeRead Bot 模块化结构说明

本项目已从单文件 `weread-bot.py` 重构为模块化结构，便于理解和维护。

## 📁 项目结构

```
weread_bot/
├── __init__.py              # 包初始化
├── core/                    # 核心模型与枚举
│   ├── constants.py
│   ├── enums.py
│   └── models.py
├── infra/                   # 基础设施（工具、HTTP、日志、CURL解析）
│   ├── utils.py
│   ├── http_client.py
│   ├── curl_parser.py
│   └── logging_config.py
├── config/                  # 配置管理
│   └── config.py
├── features/                # 业务功能
│   ├── notification.py
│   ├── reading_manager.py
│   └── session_manager.py
├── app/                     # 应用层
│   ├── application.py
│   └── main.py
└── README.md

weread-bot.py                # 向后兼容的入口文件（调用 app/main.py）
```

## 📦 模块说明

### 核心模块（core）
- **constants.py**: 项目常量
- **enums.py**: 枚举类型
- **models.py**: 所有数据类

### 基础设施（infra）
- **utils.py**: 随机数、速率限制、User-Agent 轮换
- **curl_parser.py**: CURL 解析
- **http_client.py**: 异步请求、重试、限速
- **logging_config.py**: 日志配置

### 配置（config）
- **config.py**: YAML/环境变量加载与合并

### 业务功能（features）
- **reading_manager.py**: 阅读策略与人类行为模拟
- **notification.py**: 通知渠道实现
- **session_manager.py**: 会话管理、Cookie 刷新

### 应用层（app）
- **application.py**: 应用主类，多用户/模式调度
- **main.py**: 主入口，参数解析、依赖检查、启动

## 🔄 模块依赖关系

```
app/main.py
  ├── config/config.py (配置管理)
  ├── app/application.py (应用主类)
  │   ├── features/session_manager.py
  │   │   ├── infra/http_client.py
  │   │   ├── features/reading_manager.py
  │   │   ├── features/notification.py
  │   │   └── infra/curl_parser.py
  │   └── features/notification.py
  └── infra/logging_config.py
```

## 🚀 使用方式

### 方式一：使用新的入口文件（推荐）

```bash
python weread-bot.py --config config.yaml
```

### 方式二：直接使用模块

```bash
python -m weread_bot.app.main --config config.yaml
```

## 📝 代码组织原则

1. **单一职责**: 每个模块只负责一个明确的功能
2. **低耦合**: 模块之间通过明确的接口交互
3. **高内聚**: 相关功能集中在同一个模块中
4. **易于扩展**: 新功能可以轻松添加到相应模块

## 🔧 开发建议

- 修改配置相关功能 → `config.py`
- 修改阅读逻辑 → `reading_manager.py`
- 添加新的通知渠道 → `notification.py`
- 修改HTTP请求逻辑 → `http_client.py`
- 修改会话管理 → `session_manager.py`

## 📚 向后兼容

原有的 `weread-bot.py` 文件已更新为向后兼容的入口点，它会导入 `weread_bot.app.main` 模块并运行，确保现有脚本和文档无需修改即可使用。

