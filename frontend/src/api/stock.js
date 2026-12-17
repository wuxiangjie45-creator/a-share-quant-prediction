const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

async function requestJson(path, options = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), options.timeoutMs || 9000)

  try {
    const response = await fetch(`${API_BASE}${path}`, {
      method: options.method || 'GET',
      headers: {
        Accept: 'application/json',
        ...(options.headers || {}),
      },
      signal: controller.signal,
    })

    const contentType = response.headers.get('content-type') || ''
    const data = contentType.includes('application/json')
      ? await response.json()
      : null

    if (!response.ok || (data && data.ok === false)) {
      const errMessage =
        data?.error?.message ||
        data?.detail ||
        `请求失败 (HTTP ${response.status})`
      const error = new Error(errMessage)
      error.code = data?.error?.code || `HTTP_${response.status}`
      error.examples = data?.error?.examples || []
      throw error
    }

    return data
  } catch (err) {
    if (err.name === 'AbortError') {
      const timeoutErr = new Error('请求后端超时，请检查校园网连接或远程服务器运行状态。')
      timeoutErr.code = 'REQUEST_TIMEOUT'
      throw timeoutErr
    }
    throw err
  } finally {
    clearTimeout(timer)
  }
}

export async function checkBackendHealth() {
  const start = performance.now()
  const data = await requestJson('/health', { timeoutMs: 5000 })
  const latencyMs = Math.round(performance.now() - start)
  return { ...data, latencyMs }
}

export async function fetchMarket(rawCode, period) {
  const code = encodeURIComponent(rawCode.trim())
  return requestJson(`/stocks/${code}/market?period=${period}`, { timeoutMs: 15000 })
}

export async function fetchStockPrediction(rawCode) {
  const encoded = encodeURIComponent((rawCode || '').trim())
  if (!encoded) {
    return requestJson('/predict?code=')
  }
  return requestJson(`/stocks/${encoded}/predict`)
}

export async function fetchDisclosures(query) {
  const data = await requestJson(`/disclosures?q=${encodeURIComponent(query)}`, { timeoutMs: 18000 })
  if (!Array.isArray(data?.items)) {
    throw new Error('后端返回了无效的公告数据，请稍后重试。')
  }
  return data
}
