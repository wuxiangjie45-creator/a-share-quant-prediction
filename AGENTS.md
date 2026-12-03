# AI Agent 协作说明

## 项目约定

- 开始前阅读本文件和 `README.md`。在 `frontend/` 维护本机运行的前端，在 `backend/` 维护部署到服务器的后端源码。
- 前端通过 API 访问后端。改动接口时检查两端的调用路径和数据格式，验证实际请求能获得预期响应。
- 根据任务明确范围、关键假设和可验证的完成条件。遇到会影响交付的歧义，先向用户确认。多步骤任务写出简短计划和每步的检查方式。
- 按现有风格做最小改动，保留其他人的工作。保留现有调用行为，除非任务明确要求变更。
- 在获授权的范围内检查或操作服务器。把部署配置与实测结果分别记录，验证通过后再报告服务可用。登录凭据、密钥和令牌保存在仓库之外。
- 涉及预测或回测时，记录数据范围、时间切分和评估指标，检查是否使用了预测时点之后才可获得的信息，并按实测结果报告。

## 服务器连接与源码编辑

在本机 VS Code 安装 Remote - SSH 扩展，将以下配置加入 Windows 用户的 `%USERPROFILE%\.ssh\config`。

```sshconfig
Host course-server
    HostName 10.122.239.20
    User s2024212953
    Port 20002
```

SSH 使用 `20002` 端口。`23080` 是迁移前验证网站访问用的 HTTP 端口。服务器密码和私钥留在仓库之外，连接时按本机提示认证。

1. 在本机 VS Code 的命令面板运行 `Remote-SSH: Connect to Host...`，选择 `course-server`，连接后打开已确认的远程后端源码目录。
2. 在 VS Code 中编辑和保存文件。Remote - SSH 会直接将改动保存到服务器上的文件，无需另开 SSH 终端手动修改。
3. 在同一项任务中，把远程源码改动同步回本地 `backend/`，检查 Git 差异并运行相关检查。需要验证部署时，从本机请求已确认的后端 API。

远程后端源码目录已确认为 `~/a-share-quant/backend`，沿用 `~/website/.env` 中的 `PORT=23080`，通过目录下的 `./start.sh` 与 `./stop.sh` 管理 FastAPI 后台进程（日志位于 `~/a-share-quant/backend/logs/uvicorn.log`）。

### 虚拟网卡（TUN / Meta Tunnel）导致 SSH 超时的绕过方案

本机开启代理虚拟网卡（如 Meta Tunnel / TUN 模式）时，直连校园网内网服务器（`10.122.x.x`）可能被虚拟网卡拦截，表现为 `ping <1ms (TTL=64)`、任意端口 TCP 假通，但 SSH 报错 `Connection timed out during banner exchange`。遇到该问题时，**无需关闭虚拟网卡，也不要修改系统全局网络设置**，按以下步骤处理：

1. **单次连接绑定 `WLAN` 网卡 IPv4（首选）**：动态获取本机 `WLAN` 当前的 Preferred IPv4，通过 `ssh -4 -b <WLAN_IPv4>` 强制单次连接走物理 WLAN（注意：本机 Windows 上 `ssh -B WLAN` 会失败，必须用 `-4 -b <IPv4>`）：
   ```powershell
   $wlan = (Get-NetIPAddress -InterfaceAlias 'WLAN' -AddressFamily IPv4 | Where-Object AddressState -eq Preferred | Select-Object -First 1).IPAddress
   ssh -4 -b $wlan -p 20002 s2024212953@<服务器IP>
   ```
2. **持久化接入（`~/.ssh/config` + `ProxyCommand`）**：如需 VS Code Remote-SSH 或日常命令自动绕过虚拟网卡，可参考 `%USERPROFILE%\.ssh\b2v-server-connect.py`，在 `ProxyCommand` 脚本中动态读取 `WLAN` IPv4 并以 `socket.create_connection((host, port), source_address=(wlan_ip, 0))` 建连（解释器优先使用正常的 `py -3.13`，避开存在编码报错的 `D:\anaconda\python.exe`）。
3. **排错边界**：若绑定 `WLAN` IPv4 后仍返回 `Connection timed out`，通常说明目标 IP 已变更、未接入校园网/VPN 或端口未监听，应先核对最新服务器 IP 与网络状态，不要改动系统全局路由。
