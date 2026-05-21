# 漏洞管理系统 (Vulnerability Management System)

## 项目概述

基于前后端分离架构的漏洞管理系统，用于企业内部的漏洞全生命周期管理。

## 技术栈

### 后端
- **框架**: FastAPI 0.109.2
- **数据库**: MySQL 8.0 + SQLAlchemy 2.0.25
- **认证**: JWT (python-jose + bcrypt)
- **文件处理**: openpyxl (Excel 导入导出), aiofiles
- **API 文档**: Swagger UI (/api/docs), ReDoc (/api/redoc)

### 前端
- **框架**: Vue 3.5.32 + Vite 8.0.10
- **UI 组件**: Element Plus 2.13.7
- **状态管理**: Pinia 3.0.4
- **路由**: Vue Router 4.6.4
- **HTTP 客户端**: Axios 1.15.2
- **图表**: ECharts 6.0.0
- **工具库**: @vueuse/core 14.2.1

### 部署
- **容器化**: Docker + Docker Compose
- **服务**: MySQL, Backend (FastAPI), Frontend (Nginx)

## 核心功能模块

### 1. 认证与授权 (`/api/auth/*`)
- 用户登录/登出
- JWT Token 认证
- 密码修改
- 首次登录强制改密

### 2. 用户管理 (`/api/users/*`)
- 三种角色：Admin, Security, Developer
- 用户 CRUD 操作
- 部门管理

### 3. 资产管理 (`/api/assets/*`)
- 资产信息登记（IP、系统、技术栈等）
- 资产负责人分配
- Excel 批量导入/导出
- 资产变更历史记录
- 资产风险统计

### 4. 漏洞管理 (`/api/vulnerabilities/*`)
- 漏洞全生命周期管理：提交→分配→修复→复测→关闭
- 漏洞等级：Critical, High, Medium, Low, Info
- 漏洞来源：扫描器、渗透测试、监管通报、人工提交
- 多资产关联（一个漏洞可关联多个资产）
- Excel 模板导入/导出
- 批量分配/删除
- 附件上传（修复证明、截图等）
- 操作日志记录
- 复测记录管理
- 转为知识库文章

### 5. 知识库管理 (`/api/knowledge/*`)
- 安全知识沉淀
- 分类管理（支持多级分类）
- 漏洞转知识功能
- 知识库搜索
- 同类漏洞推荐

### 6. 统计分析 (`/api/statistics/*`)
- 全局概览统计
- 漏洞趋势分析
- 风险分布统计
- 部门/开发人员排行
- 高风险资产排行

### 7. 数据字典 (`/api/dictionaries/*`)
- 系统参数配置
- 枚举值管理

## 数据模型

### 主要数据表
- `users` - 用户表
- `assets` - 资产表
- `vulnerabilities` - 漏洞表
- `vulnerability_assets` - 漏洞资产关联表 (M:N)
- `vulnerability_logs` - 漏洞操作日志表
- `retest_records` - 复测记录表
- `vulnerability_attachments` - 漏洞附件表
- `knowledge` - 知识库文章表
- `knowledge_categories` - 知识分类表
- `dictionaries` - 数据字典表

## 目录结构

```
/workspace
├── backend/
│   ├── app/
│   │   ├── models/        # SQLAlchemy 数据模型
│   │   ├── schemas/       # Pydantic 数据验证
│   │   ├── routers/       # API 路由
│   │   ├── services/      # 业务逻辑
│   │   ├── utils/         # 工具函数
│   │   ├── middleware/    # 中间件
│   │   ├── config.py      # 配置管理
│   │   ├── database.py    # 数据库连接
│   │   └── main.py        # FastAPI 应用入口
│   ├── requirements.txt   # Python 依赖
│   ├── init_db.py         # 数据库初始化脚本
│   └── Dockerfile         # 后端 Docker 镜像
├── frontend/
│   ├── src/
│   │   ├── api/           # API 客户端
│   │   ├── assets/        # 静态资源
│   │   ├── layouts/       # 布局组件
│   │   ├── router/        # 路由配置
│   │   ├── stores/        # Pinia 状态管理
│   │   ├── views/         # 页面组件
│   │   └── main.js        # 应用入口
│   ├── package.json       # Node.js 依赖
│   └── vite.config.js     # Vite 配置
├── templates/             # Excel 模板文件
├── uploads/               # 上传文件存储
├── docker-compose.yml     # Docker Compose 配置
├── Dockerfile             # 后端 Dockerfile
├── Dockerfile.frontend    # 前端 Dockerfile
└── [迁移脚本文件]
```

## 默认账号

| 用户名 | 密码 | 角色 | 部门 |
|--------|------|------|------|
| admin | Admin123* | Admin | IT |
| security | Security123* | Security | 安全部 |
| developer | Developer123* | Developer | 研发部 |


## 开发注意事项

### 权限控制
- Admin: 全部权限
- Security: 漏洞管理、资产管理、知识库管理（不能管理用户）
- Developer: 只能查看和处理分配给自己的漏洞

### 漏洞状态流转
```
SUBMITTED (提交) → ASSIGNED (已分配) → FIXING (修复中) → RETEST (复测) → CLOSED (关闭)
                                     ↓                        ↑
                                     └────────────────────────┘
```

### 文件上传
- 漏洞附件存储在 `uploads/vulnerabilities/<vuln_id>/`
- 支持的附件类型：图片、文档、压缩包等常见格式

### 前后端代理配置
- 前端 Vite 开发服务器配置了 `/api` 代理到后端 `http://localhost:8000`
- 生产环境通过 Nginx 统一转发

## 下一步开发计划

1. **功能增强**
   - 漏洞扫描器集成（自动导入扫描结果）
   - 邮件/钉钉通知（漏洞分配、到期提醒）
   - 漏洞 SLA 管理（根据等级设定修复期限）
   - 漏洞重开机制

2. **用户体验**
   - 漏洞详情页时间线展示
   - 批量操作优化
   - 高级搜索和筛选
   - 自定义仪表盘

3. **安全性**
   - 增加双因素认证
   - 操作审计日志增强
   - 敏感数据加密存储

4. **性能优化**
   - 大数据量分页优化
   - 统计分析缓存
   - 前端组件懒加载

