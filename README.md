# A 股量化预测系统

本项目用于开发一套前后端分离的 A 股量化预测系统。开发期前端在本机独立运行，通过 API 访问部署在服务器上的后端；生产部署时将前端静态构建产物与 FastAPI 后端统一托管于课程服务器 `23080` 端口对外提供在线访问。

## 项目交付链接

- **代码仓库**：https://github.com/wuxiangjie45-creator/a-share-quant-prediction
- **课程服务器**（需校园网或校内 VPN）：http://10.122.239.20:23080/

## 第三阶段 · 个股行情看板

首页输入 `600519`、`sz300750` 或 `920799.BJ`，点击「查行情」获取最新可用数据。切换「日 K」和「分时」可重新拉取行情。鼠标悬停可查看价格、指标和成交量，滚轮或底部滑块可缩放时间范围。两个指标组可独立开关。数据按请求更新，可能延迟，休市时以页面显示的交易日为准。「模拟预测」保留第一阶段演示数据，与行情看板分开。

- **日 K** 采用腾讯证券不复权行情，最多展示 250 个交易日，默认聚焦最近约 60 日。北交所用新浪财经补充历史日线，末日取腾讯快照。
- **分时** 使用腾讯证券最近交易日的一分钟成交价。对累计量逐点做差，保留 09:30–11:30、13:00–15:00，首点计入开盘集合竞价。成交量统一用手表示，腾讯科创板及新浪日线原始股数除以 100。
- **后端指标** 按时间顺序计算最近 5、10、20 个点的简单移动平均值。布林带以 MA20 为中轨，上下轨为中轨加减两倍同期总体标准差，参考 [John Bollinger 的计算说明](https://www.bollingerbands.com/bollinger-bands)。日线用收盘价，分时用分钟价格，窗口不足返回 null。日成交量达到此前 5 个交易日均量的 2 倍时，在量柱上标记橙色菱形。
- **实测截图** [贵州茅台日 K](output/playwright/stage3-day.png) · [中芯国际分时](output/playwright/stage3-minute.png)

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

### 实测结果（2026-12-17，第三阶段）

- 课程服务器部署 v0.3.0。通过 WLAN 访问首页、构建资源和健康检查均返回 200，首页与脚本、样式逐文件对比一致。系统缺少 ensurepip，启动脚本使用当前账号的 Python 用户依赖。
- 收盘后抽查 600519、300750、000001、601318、002594、688981、600512、920799，均返回 250 根日 K 和 242 个分时点。复算均线和布林带，核对分时末价、分时量合计与日 K 收盘价、成交量，均一致。未验证交易时段的延迟。
- 非法代码返回 400，无记录的 605999 返回 404。模拟预测仍标记 `is_mock: true`，600519 公告查询返回 12 条。后端测试在 `backend/` 下运行 `python -m unittest discover -s tests -v`。
- 若本机代理拦截校园网地址，已配置课程服务器 SSH 的开发者可运行 `ssh -N -L 127.0.0.1:23080:127.0.0.1:23080 course-server`，保持连接后访问 http://127.0.0.1:23080/ 。此入口转发至已部署的前后端。

### 历史实测（2026-12-03，第一阶段）

- 在线访问地址 `http://10.122.239.20:23080/` 跨机实测可用：首页 HTML、`/assets/*` 静态脚本与 `GET /api/health` 均返回 `200 OK`。
- 本机前端开发服务 `http://127.0.0.1:5173` 跨机调用远程后端无 CORS 或代理报错：
  - 支持纯 6 位代码及前后缀归一化（如 `sh600519` → `600519.SH`、`300750` → `300750.SZ`）；
  - 热门预设标的与任意合规沪深北 6 位代码（如 `600512`）均可稳定返回确定性 Mock 行情、近 20 日历史走势 + 未来 5 日预测区间带及量化信号摘要；
  - 非法输入（如 `abc`）返回 `400 INVALID_STOCK_CODE` 结构化中文提示，前端优雅提示无报错。
- **模拟预测**：第一阶段行情和预测接口使用确定性模拟数据，响应显式标记 `"is_mock": true`。

## API 契约（v0.3）

| 方法与路径 | 说明 |
| --- | --- |
| `GET /api/health` | 服务在线健康检查，区分真实行情与模拟预测 |
| `GET /api/stocks/{code}/market?period=day` | 真实行情快照、日 K、成交量与技术指标，`period=minute` 获取分时。行情源异常返回 502，不填充模拟数据 |
| `GET /api/stocks/presets` | 获取精选热门 A 股预设列表 |
| `GET /api/stocks/{code}/predict` | 模拟演示，输入 6 位 A 股代码（兼容 `sh`/`sz`/`bj` 前后缀），返回模拟行情快照、20 日历史序列、5 日预测中枢与置信上下轨、多因子量化信号摘要 |
| `GET /api/disclosures?q=600519` | 按 A 股代码或关键词查询巨潮资讯网近 180 天公告，单次抓取最多 12 条源记录 |

## 上市公司公告

在首页的「上市公司公告」填写股票代码（如 `600519.SH`）或关键词（如 `回购`），即可查看清洗后的标题、证券信息、披露日期和原文 PDF。系统还会尝试提取最新两条公告的 PDF 首页正文片段。「原始数据」可展开源站 JSON 和已提取的原始文本。

后端按公告 ID 去重，使用 SQLite 保存原始记录和清洗后的字段。数据库默认生成在 `backend/data/disclosures.sqlite3`，也可通过 `DISCLOSURE_DB_PATH` 指定路径。重复查询同一份公告时保留一条入库记录。

## 快速启动指南

### 1. 本机开发启动前端

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问 `http://127.0.0.1:5173`。

如需联调本机后端，从项目根目录启动 FastAPI，再在前端的 PowerShell 窗口设置代理目标。

```powershell
py -3.13 -m pip install -r backend/requirements.txt
py -3.13 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8765
```

```powershell
cd frontend
$env:VITE_BACKEND_TARGET = 'http://127.0.0.1:8765'
$env:VITE_BACKEND_LABEL = '127.0.0.1:8765'
npm run dev
```

### 2. 远程服务器启停服务

```bash
ssh course-server
cd ~/a-share-quant/backend
./start.sh   # 启动或重启后台服务
./stop.sh    # 停止后台服务
```
