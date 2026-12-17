<script setup>
import { computed, onMounted, ref } from 'vue'
import { checkBackendHealth, fetchStockPrediction } from './api/stock'
import QuantIcon from './components/QuantIcon.vue'
import MarketBoard from './components/MarketBoard.vue'
import StockDisclosures from './components/StockDisclosures.vue'
import PriceForecastChart from './components/PriceForecastChart.vue'
import QuantSignalCard from './components/QuantSignalCard.vue'

const QUICK_STOCKS = [
  { code: '600519', name: '贵州茅台' },
  { code: '300750', name: '宁德时代' },
  { code: '000001', name: '平安银行' },
  { code: '601318', name: '中国平安' },
  { code: '002594', name: '比亚迪' },
  { code: '688981', name: '中芯国际' },
]

const backendLabel = import.meta.env.VITE_BACKEND_LABEL || '10.122.239.20:23080'

const isDark = ref(true)
const marketMode = ref(true)
const marketCode = ref('')
const stockInput = ref('')
const loading = ref(false)
const errorState = ref(null)
const result = ref(null)

const healthStatus = ref({
  state: 'checking', // 'checking' | 'online' | 'offline'
  latencyMs: null,
  message: '正在检测后端连接...',
})

function applyTheme(dark) {
  isDark.value = dark
  document.documentElement.classList.toggle('dark', dark)
}

function toggleTheme() {
  applyTheme(!isDark.value)
}

async function refreshHealth() {
  healthStatus.value = {
    state: 'checking',
    latencyMs: null,
    message: '检测中...',
  }
  try {
    const info = await checkBackendHealth()
    healthStatus.value = {
      state: 'online',
      latencyMs: info.latencyMs,
      message: `后端在线 · ${backendLabel}`,
    }
  } catch (err) {
    healthStatus.value = {
      state: 'offline',
      latencyMs: null,
      message: err.message || '后端暂未连通',
    }
  }
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function handleQuery(customCode) {
  if (typeof customCode === 'string') {
    stockInput.value = customCode
  }

  const queryText = stockInput.value.trim()
  loading.value = true
  errorState.value = null

  try {
    // 保留至少 350ms 的流光加载过渡，让交互动效自然顺滑
    const [data] = await Promise.all([
      fetchStockPrediction(queryText),
      sleep(350),
    ])
    result.value = data
    if (healthStatus.value.state !== 'online') {
      refreshHealth()
    }
  } catch (err) {
    errorState.value = {
      code: err.code || 'ERROR',
      message: err.message || '查询失败，请稍后重试。',
      examples: err.examples || [],
    }
  } finally {
    loading.value = false
  }
}

const isUp = computed(() => (result.value?.quote?.change ?? 0) >= 0)

const priceColorClass = computed(() =>
  isUp.value
    ? 'text-rose-500 dark:text-rose-400'
    : 'text-emerald-600 dark:text-emerald-400',
)

const changePillClass = computed(() =>
  isUp.value
    ? 'bg-rose-500/12 text-rose-600 dark:text-rose-300 border-rose-500/25'
    : 'bg-emerald-500/12 text-emerald-600 dark:text-emerald-300 border-emerald-500/25',
)

onMounted(() => {
  applyTheme(true)
  refreshHealth()
})
</script>

<template>
  <div class="relative min-h-screen overflow-x-hidden flex flex-col">
    <!-- 背景星云极光环境光晕 -->
    <div v-if="!marketMode" class="pointer-events-none fixed inset-0 overflow-hidden -z-10">
      <div
        class="absolute -top-40 left-1/2 -translate-x-1/2 w-[780px] h-[420px] rounded-full blur-[130px] opacity-25 dark:opacity-30 transition-opacity duration-500"
        style="background: linear-gradient(125deg, #4285F4 0%, #9B72CB 52%, #D96570 100%)"
      />
      <div
        class="absolute bottom-[-180px] right-[-120px] w-[460px] h-[460px] rounded-full blur-[140px] opacity-15 dark:opacity-20"
        style="background: radial-gradient(circle, #4285F4 0%, transparent 70%)"
      />
    </div>

    <!-- 顶部状态导航栏 -->
    <header class="w-full max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center gap-x-5 sm:gap-x-9 gap-y-3">
      <div
        class="flex items-center gap-2.5 cursor-pointer group"
        @click="marketMode = true; result = null; errorState = null"
      >
        <QuantIcon :size="28" variant="brand" />
        <div class="flex items-baseline gap-2">
          <span class="text-lg font-semibold tracking-tight text-slate-900 dark:text-white">
            A 股<span class="aurora-gradient-text font-bold">量化</span>
          </span>
        </div>
      </div>

      <nav class="flex items-center gap-4 sm:gap-6 text-sm font-medium text-slate-500 dark:text-slate-400 order-last sm:order-none w-full sm:w-auto">
        <button v-for="tab in ['行情看板', '模拟预测']" :key="tab"
          class="py-1 border-b-2 transition-colors"
          :class="marketMode === (tab === '行情看板') ? 'border-indigo-400 text-indigo-600 dark:text-indigo-300' : 'border-transparent hover:text-indigo-400'"
          @click="marketMode = tab === '行情看板'">{{ tab }}</button>
        <a href="#stock-disclosures" class="hover:text-indigo-400">公司公告</a>
      </nav>
      <div class="ml-auto flex items-center gap-2 sm:gap-3">
        <!-- Mock 模式显式标识 -->
        <span
          v-if="!marketMode"
          class="hidden lg:inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/25"
          title="行情与量化推演使用 Mock 演示数据"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-amber-400" />
          行情推演为 Mock
        </span>

        <!-- 远程后端实时连通状态灯（点击可重测） -->
        <button
          type="button"
          class="inline-flex items-center gap-2 text-xs px-3 py-1.5 rounded-full border transition-colors"
          :class="{
            'bg-emerald-500/10 border-emerald-500/25 text-emerald-700 dark:text-emerald-300': healthStatus.state === 'online',
            'bg-amber-500/10 border-amber-500/25 text-amber-700 dark:text-amber-300': healthStatus.state === 'checking',
            'bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-300': healthStatus.state === 'offline',
          }"
          :title="healthStatus.message + '（点击重新检测）'"
          @click="refreshHealth"
        >
          <span
            class="w-2 h-2 rounded-full"
            :class="{
              'bg-emerald-400 shadow-[0_0_8px_#34d399]': healthStatus.state === 'online',
              'bg-amber-400 animate-pulse': healthStatus.state === 'checking',
              'bg-rose-500': healthStatus.state === 'offline',
            }"
          />
          <span class="font-mono">
            <template v-if="healthStatus.state === 'online'">
              服务在线 <span class="hidden md:inline">· {{ healthStatus.latencyMs }}ms</span>
            </template>
            <template v-else-if="healthStatus.state === 'checking'">
              连接检测中...
            </template>
            <template v-else>
              后端未连接 · 点击重试
            </template>
          </span>
        </button>

        <!-- 明暗主题切换按钮 -->
        <button
          type="button"
          class="p-2 rounded-full border border-slate-200/80 dark:border-white/10 bg-white/80 dark:bg-slate-900/70 text-slate-600 dark:text-slate-300 hover:border-purple-400/50 transition"
          :title="isDark ? '切换为清爽浅色模式' : '切换为深空流光暗色模式'"
          @click="toggleTheme"
        >
          <!-- Sun Icon -->
          <svg v-if="isDark" xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
          </svg>
          <!-- Moon Icon -->
          <svg v-else xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
          </svg>
        </button>
      </div>
    </header>

    <!-- 主内容区：未查询时垂直居中聚焦开场，查询后平滑上移展开面板 -->
    <main
      class="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 pb-14 transition-all duration-500"
      :class="marketMode || result ? 'pt-2 sm:pt-3' : 'pt-[11vh] sm:pt-[15vh]'"
    >
      <MarketBoard v-show="marketMode" :stocks="QUICK_STOCKS" :is-dark="isDark" @stock="marketCode = $event" />
      <template v-if="!marketMode">
      <!-- Hero 标题（首次开场大幅展示，出结果后优雅收起） -->
      <div
        v-if="!result"
        class="text-center max-w-2xl mx-auto mb-8 space-y-3"
      >
        <div class="inline-flex items-center justify-center p-3 rounded-2xl bg-white/70 dark:bg-white/[0.04] border border-slate-200/70 dark:border-white/10 shadow-sm mb-2">
          <QuantIcon :size="44" variant="brand" />
        </div>
        <h1 class="text-3xl sm:text-5xl font-bold tracking-tight">
          <span class="aurora-gradient-text">输入 A 股代码</span>
          <span class="text-slate-800 dark:text-slate-100">，洞见量化趋势</span>
        </h1>
        <p class="text-sm sm:text-base text-slate-500 dark:text-slate-400">
          支持沪深北 6 位股票代码及 <code class="font-mono text-xs px-1.5 py-0.5 rounded bg-slate-200/70 dark:bg-white/10">sh600519</code> /
          <code class="font-mono text-xs px-1.5 py-0.5 rounded bg-slate-200/70 dark:bg-white/10">300750.SZ</code> 自动归一化解析
        </p>
      </div>

      <!-- 极光流光搜索框 -->
      <section class="max-w-2xl mx-auto">
        <form @submit.prevent="handleQuery()">
          <div class="aurora-border-shell" :class="{ 'is-loading': loading }">
            <div
              class="flex items-center gap-3 rounded-[1.28rem] bg-white dark:bg-[#0E1322] px-4 py-2.5 sm:py-3"
            >
              <QuantIcon :size="22" variant="search" :loading="loading" />

              <input
                v-model="stockInput"
                type="text"
                autocomplete="off"
                spellcheck="false"
                placeholder="输入 6 位 A 股代码，例如 600519、sz300750、000001.SZ..."
                class="flex-1 bg-transparent text-sm sm:text-base text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none font-mono"
              />

              <button
                v-if="stockInput"
                type="button"
                class="text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 px-1.5"
                title="清空输入"
                @click="stockInput = ''"
              >
                ✕
              </button>

              <button
                type="submit"
                :disabled="loading"
                class="shrink-0 inline-flex items-center gap-1.5 rounded-xl px-4 sm:px-5 py-2 text-xs sm:text-sm font-semibold text-white shadow-sm transition-all disabled:opacity-60 hover:brightness-110 active:scale-[0.98]"
                style="background: linear-gradient(110deg, #4285F4 0%, #9B72CB 55%, #D96570 100%)"
              >
                <span>{{ loading ? '推演中...' : '量化推演' }}</span>
                <span v-if="!loading" aria-hidden="true">→</span>
              </button>
            </div>
          </div>
        </form>

        <!-- 快捷股票胶囊栏 -->
        <div class="flex flex-wrap items-center justify-center gap-2 mt-3.5">
          <span class="text-xs text-slate-400 dark:text-slate-500 mr-0.5">热门标的：</span>
          <button
            v-for="item in QUICK_STOCKS"
            :key="item.code"
            type="button"
            :disabled="loading"
            class="text-xs px-3 py-1 rounded-full border transition-all"
            :class="
              result?.quote?.code === item.code
                ? 'border-purple-400/60 bg-purple-500/15 text-purple-700 dark:text-purple-200 font-medium'
                : 'border-slate-200/80 dark:border-white/10 bg-white/70 dark:bg-white/[0.03] text-slate-600 dark:text-slate-300 hover:border-indigo-400/50 hover:text-indigo-600 dark:hover:text-indigo-300'
            "
            @click="handleQuery(item.code)"
          >
            <span class="font-mono mr-1 opacity-80">{{ item.code }}</span>
            <span>{{ item.name }}</span>
          </button>
          <a
            v-if="result"
            href="#stock-disclosures"
            class="text-xs px-3 py-1 rounded-full border border-indigo-400/35 text-indigo-700 dark:text-indigo-200 hover:bg-indigo-500/10 transition"
          >
            查询公司公告 ↓
          </a>
        </div>
      </section>

      <!-- 结构化异常提示条 -->
      <Transition name="fade-slide">
        <div
          v-if="errorState"
          class="max-w-2xl mx-auto mt-5 rounded-2xl border border-rose-500/30 bg-rose-500/10 backdrop-blur-md px-4 py-3.5 text-sm text-rose-700 dark:text-rose-200 flex items-start justify-between gap-3"
        >
          <div class="space-y-1">
            <div class="font-semibold flex items-center gap-2">
              <span>无法完成股票代码解析或请求</span>
              <span class="text-[11px] font-mono px-1.5 py-0.5 rounded bg-rose-500/15">
                {{ errorState.code }}
              </span>
            </div>
            <p class="text-xs sm:text-sm opacity-90">{{ errorState.message }}</p>
          </div>
          <button
            type="button"
            class="text-xs opacity-70 hover:opacity-100 px-1"
            @click="errorState = null"
          >
            关闭
          </button>
        </div>
      </Transition>

      <!-- 结果展示主面板 -->
      <Transition name="fade-slide" mode="out-in">
        <section
          v-if="result"
          :key="result.quote.symbol"
          class="mt-7 space-y-5"
        >
          <!-- 顶部股票核心行情快照卡片 -->
          <div
            class="rounded-3xl border border-slate-200/80 dark:border-white/10 bg-white/85 dark:bg-slate-900/65 backdrop-blur-xl p-5 sm:p-6 shadow-sm"
          >
            <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
              <!-- 左侧：股票名称、板块标签与最新价格 -->
              <div class="flex flex-wrap items-baseline gap-x-6 gap-y-3">
                <div>
                  <div class="flex flex-wrap items-center gap-2">
                    <h2 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">
                      {{ result.quote.name }}
                    </h2>
                    <span class="font-mono text-sm px-2.5 py-0.5 rounded-lg bg-slate-100 dark:bg-white/10 text-slate-700 dark:text-slate-200">
                      {{ result.quote.symbol }}
                    </span>
                    <span class="text-xs px-2.5 py-0.5 rounded-lg bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border border-indigo-500/20">
                      {{ result.quote.board }}
                    </span>
                    <span
                      v-if="result.is_mock"
                      class="text-xs px-2.5 py-0.5 rounded-lg bg-amber-500/12 text-amber-700 dark:text-amber-300 border border-amber-500/25"
                    >
                      Mock 占位数据
                    </span>
                  </div>
                  <p class="text-xs text-slate-500 dark:text-slate-400 mt-1">
                    {{ result.quote.sector }} · 输入源 <code class="font-mono">{{ result.meta.normalized_from }}</code>
                  </p>
                </div>

                <div class="flex items-baseline gap-3">
                  <span class="text-3xl sm:text-4xl font-bold font-mono tracking-tight" :class="priceColorClass">
                    ¥{{ result.quote.price.toFixed(2) }}
                  </span>
                  <span class="text-xs sm:text-sm font-mono font-semibold px-2.5 py-1 rounded-xl border" :class="changePillClass">
                    {{ result.quote.change >= 0 ? '+' : '' }}{{ result.quote.change.toFixed(2) }}
                    ({{ result.quote.change_pct >= 0 ? '+' : '' }}{{ result.quote.change_pct.toFixed(2) }}%)
                  </span>
                </div>
              </div>

              <!-- 右侧：六宫格盘口核心指标 -->
              <div class="grid grid-cols-3 sm:grid-cols-6 gap-3 lg:gap-4 pt-3 lg:pt-0 border-t lg:border-t-0 border-slate-200/70 dark:border-white/10">
                <div>
                  <div class="text-[11px] text-slate-400 dark:text-slate-500">今开</div>
                  <div class="text-sm font-mono font-semibold text-slate-800 dark:text-slate-100 mt-0.5">
                    ¥{{ result.quote.open_price.toFixed(2) }}
                  </div>
                </div>
                <div>
                  <div class="text-[11px] text-slate-400 dark:text-slate-500">最高</div>
                  <div class="text-sm font-mono font-semibold text-rose-500 dark:text-rose-400 mt-0.5">
                    ¥{{ result.quote.high.toFixed(2) }}
                  </div>
                </div>
                <div>
                  <div class="text-[11px] text-slate-400 dark:text-slate-500">最低</div>
                  <div class="text-sm font-mono font-semibold text-emerald-600 dark:text-emerald-400 mt-0.5">
                    ¥{{ result.quote.low.toFixed(2) }}
                  </div>
                </div>
                <div>
                  <div class="text-[11px] text-slate-400 dark:text-slate-500">昨收</div>
                  <div class="text-sm font-mono font-semibold text-slate-800 dark:text-slate-100 mt-0.5">
                    ¥{{ result.quote.prev_close.toFixed(2) }}
                  </div>
                </div>
                <div>
                  <div class="text-[11px] text-slate-400 dark:text-slate-500">成交额</div>
                  <div class="text-sm font-mono font-semibold text-slate-800 dark:text-slate-100 mt-0.5">
                    {{ result.quote.turnover_yi.toFixed(2) }} 亿
                  </div>
                </div>
                <div>
                  <div class="text-[11px] text-slate-400 dark:text-slate-500">PE (TTM)</div>
                  <div class="text-sm font-mono font-semibold text-slate-800 dark:text-slate-100 mt-0.5">
                    {{ result.quote.pe_ttm.toFixed(1) }}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 下方主视图：左侧 8 列 ECharts 趋势预测图 + 右侧 4 列多因子量化信号卡 -->
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
            <PriceForecastChart
              class="lg:col-span-8"
              :history="result.history"
              :forecast="result.forecast"
              :stock-name="result.quote.name"
              :symbol="result.quote.symbol"
              :is-dark="isDark"
            />
            <QuantSignalCard
              class="lg:col-span-4"
              :signal="result.signal"
              :meta="result.meta"
            />
          </div>
        </section>
      </Transition>
      </template>
      <StockDisclosures :stock-code="marketMode ? marketCode : result?.quote?.code" />
    </main>
  </div>
</template>
