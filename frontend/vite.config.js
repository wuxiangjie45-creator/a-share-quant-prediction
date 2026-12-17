import http from 'node:http'
import os from 'node:os'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

/**
 * 动态探测本机物理无线网卡 (WLAN / Wi-Fi) IPv4 地址。
 * 当本机开启 Meta Tunnel / TUN 虚拟网卡时，绑定物理 WLAN 源地址直连校园网服务器 (10.122.x.x)，
 * 避免开发代理请求被虚拟网卡拦截导致超时，且无需修改任何系统全局网络配置。
 */
function detectWlanIPv4() {
  const interfaces = os.networkInterfaces()
  for (const name of ['WLAN', 'Wi-Fi', 'Wireless LAN adapter Wi-Fi']) {
    const entries = interfaces[name]
    if (!entries) continue
    const match = entries.find((item) => item.family === 'IPv4' && !item.internal)
    if (match?.address) return match.address
  }
  return null
}

function isLoopbackHost(urlString) {
  try {
    const { hostname } = new URL(urlString)
    return hostname === 'localhost' || hostname === '127.0.0.1' || hostname === '::1'
  } catch {
    return false
  }
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const backendTarget = env.VITE_BACKEND_TARGET || 'http://10.122.239.20:23080'
  const bindWlan = env.VITE_BIND_WLAN !== 'false'
  const wlanIp = !isLoopbackHost(backendTarget) && bindWlan ? detectWlanIPv4() : null

  const proxyAgent = wlanIp
    ? new http.Agent({ keepAlive: true, localAddress: wlanIp })
    : undefined

  if (wlanIp) {
    console.log(`[vite-proxy] Forwarding /api -> ${backendTarget} (bound to WLAN ${wlanIp})`)
  } else {
    console.log(`[vite-proxy] Forwarding /api -> ${backendTarget}`)
  }

  const apiProxy = {
    target: backendTarget,
    changeOrigin: true,
    agent: proxyAgent,
    timeout: 8000,
    proxyTimeout: 8000,
    configure: (proxy) => {
      proxy.on('error', (err, _req, res) => {
        if (res && !res.headersSent) {
          res.writeHead(502, { 'Content-Type': 'application/json; charset=utf-8' })
          res.end(
            JSON.stringify({
              ok: false,
              error: {
                code: 'BACKEND_UNREACHABLE',
                message: `无法连接后端服务 (${backendTarget})：${err.message}。请确认远程后端已启动且校园网可达。`,
              },
            }),
          )
        }
      })
    },
  }

  return {
    plugins: [vue()],
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            echarts: ['echarts'],
          },
        },
      },
    },
    server: {
      host: '127.0.0.1',
      port: 5173,
      proxy: {
        '/api/disclosures': { ...apiProxy, timeout: 16000, proxyTimeout: 16000 },
        '/api/stocks': { ...apiProxy, timeout: 14000, proxyTimeout: 14000 },
        '/api': apiProxy,
      },
    },
  }
})
