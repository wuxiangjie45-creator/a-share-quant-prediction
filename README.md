# A 股量化预测系统

本项目用于开发一套前后端分离的 A 股量化预测系统。开发期前端在本机独立运行，通过 API 访问部署在服务器上的后端；生产部署时将前端静态构建产物与 FastAPI 后端统一托管于课程服务器 `23080` 端口对外提供在线访问。

## 项目交付链接

- **代码仓库**：https://github.com/wuxiangjie45-creator/a-share-quant-prediction
- **在线访问地址**（校园网 / 校内 VPN 可达）：http://10.122.239.20:23080/ （或 http://bupt.ibyteai.com:23080/）

## 工作区与技术栈

| 路径 | 技术栈 | 用途 |
| --- | --- | --- |
| `frontend/` | Vue 3 (JS) + Vite + Tailwind CSS + ECharts | 前端源码，在本机开发和运行（极光流光渐变主题，支持亮/暗切换） |
| `backend/` | FastAPI + Uvicorn + Pydantic v2 | 后端源码，提供 REST API 并在服务器同端口静态托管前端构建产物 |
| `report/` | LaTeX (XeLaTeX) | 1 页纸学术范式课程实践报告源码（`main.tex`）、配套字体与实测编译 PDF（`main.pdf`） |
| `AGENTS.md` | Markdown | AI Agent 在本项目中的协作与验证规则 |

## 部署配置与实测状态

### 部署配置

- **目标服务器**：`10.122.239.20`（主机名 `bupt.ibyteai.com`，SSH 别名 `course-server`，端口 `20002`）
- **远程后端目录**：`/home/s2024212953/a-share-quant/backend`
- **远程前端静态目录**：`/home/s2024212953/a-share-quant/frontend_dist`（由 `backend/app/main.py` 挂载至 `/` 与 `/assets`）
- **统一监听地址**：`0.0.0.0:23080`（读取 `~/website/.env` 中 `PORT=23080`）
- **常驻启停脚本**：`./start.sh`（自动安装依赖、后台常驻运行并写入 `uvicorn.pid` 与 `logs/uvicorn.log`）、`./stop.sh`
- **本机前端开发地址**：`http://127.0.0.1:5173`（`vite.config.js` 自动识别本机 `WLAN` 物理网卡源地址将 `/api` 代理转发至 `http://10.122.239.20:23080`，绕过本机虚拟网卡拦截）

### 实测结果（2026-12-03）

- 在线访问地址 `http://10.122.239.20:23080/` 跨机实测可用：首页 HTML、`/assets/*` 静态脚本与 `GET /api/health` 均返回 `200 OK`。
- 本机前端开发服务 `http://127.0.0.1:5173` 跨机调用远程后端无 CORS 或代理报错：
  - 支持纯 6 位代码及前后缀归一化（如 `sh600519` → `600519.SH`、`300750` → `300750.SZ`）；
  - 热门预设标的与任意合规沪深北 6 位代码（如 `600512`）均可稳定返回确定性 Mock 行情、近 20 日历史走势 + 未来 5 日预测区间带及量化信号摘要；
  - 非法输入（如 `abc`）返回 `400 INVALID_STOCK_CODE` 结构化中文提示，前端优雅提示无报错。
- **当前阶段声明**：当前后端处于初版链路联调阶段，所有接口响应均显式标记 `"is_mock": true`，尚未接入实盘历史数据源与训练预测模型。

## API 契约（v0.1 初版）

| 方法与路径 | 说明 |
| --- | --- |
| `GET /api/health` | 服务在线健康检查及 Mock 模式状态 |
| `GET /api/stocks/presets` | 获取精选热门 A 股预设列表 |
| `GET /api/stocks/{code}/predict` | 输入 6 位 A 股代码（兼容 `sh`/`sz`/`bj` 前后缀），返回标准化行情快照、20 日历史序列、5 日预测中枢与置信上下轨、多因子量化信号摘要 |

## 快速启动指南

### 1. 本机开发启动前端

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问 `http://127.0.0.1:5173`。

### 2. 远程服务器启停服务

```bash
ssh course-server
cd ~/a-share-quant/backend
./start.sh   # 启动或重启后台服务
./stop.sh    # 停止后台服务
```
