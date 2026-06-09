# Vulnerability Management System (VMS)

企业级漏洞管理系统 - 漏洞全生命周期管理平台

## 简介

VMS（漏洞管理系统）是一个基于前后端分离架构的企业级漏洞管理平台，支持漏洞的发现、分配、修复、复测、关闭等全生命周期管理，并提供资产扫描器集成、知识库管理、统计分析等功能。

## 技术栈

### 后端
- **FastAPI** - 现代高性能 Python Web 框架
- **MySQL 5.7** - 关系型数据库
- **SQLAlchemy** - ORM 框架
- **JWT** - 用户认证

### 前端
- **Vue 3** - 渐进式前端框架
- **Element Plus** - UI 组件库
- **Pinia** - 状态管理
- **Vite** - 构建工具
- **ECharts** - 数据可视化

### 部署
- **Docker** - 容器化
- **Nginx** - Web 服务器

## 功能特性

### 漏洞管理
- 漏洞全生命周期管理（提交 → 分配 → 修复 → 复测 → 关闭）
- 漏洞等级：严重、高危、中危、低危、信息
- 漏洞来源：扫描器、渗透测试、监管通报、人工提交
- 多资产关联
- Excel 批量导入/导出
- 附件上传
- 操作日志记录

### 资产管理
- 资产信息登记（IP、系统、技术栈等）
- 资产负责人分配
- 部门管理
- Excel 批量导入/导出
- 资产风险统计

### 扫描器集成
- 支持多种扫描器集成
- 自动化漏洞发现
- 扫描任务管理
- 扫描结果自动导入

### 知识库
- 漏洞解决方案知识库
- 智能推荐
- 分类管理

### 统计分析
- 漏洞趋势分析
- 风险分布统计
- 漏洞类型排行榜
- 高危资产 TOP 10

### 用户权限
- 三种角色：管理员、安全人员、开发人员
- 细粒度权限控制

## 快速开始

### 环境要求

- Docker >= 20.10
- Docker Compose >= 1.29

### 部署步骤

1. 克隆项目

2. 启动服务
```bash
docker-compose up -d
```

3. 访问系统
http://localhost

### 默认账户

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | Admin123* |
| 安全人员 | security | Security123* |
| 开发人员 | developer | Developer123* |

## 项目结构

```
vms_v18/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── models/         # 数据模型
│   │   ├── schemas/        # Schema 定义
│   │   ├── routers/        # API 路由
│   │   ├── services/       # 服务层
│   │   ├── utils/          # 工具函数
│   │   ├── database.py    # 数据库连接
│   │   └── main.py        # 应用入口
│   ├── init_db.py          # 数据库初始化
│   ├── requirements.txt    # Python 依赖
│   └── Dockerfile          # Docker 配置
│
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── api/           # API 客户端
│   │   ├── components/    # 组件
│   │   ├── layouts/       # 布局
│   │   ├── router/       # 路由
│   │   ├── stores/        # 状态管理
│   │   └── views/        # 页面视图
│   ├── dist/              # 构建产物
│   ├── package.json       # Node 依赖
│   └── vite.config.js     # Vite 配置
│
├── docker-compose.yml     # Docker 编排
├── Dockerfile             # 后端 Dockerfile
└── Dockerfile.frontend    # 前端 Dockerfile
```

## 许可证

MIT License

## 感谢

感谢@rabbitmask的BeforeDawn项目提供的思路
