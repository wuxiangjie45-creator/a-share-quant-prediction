<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { fetchMarket } from '../api/stock'
import QuantIcon from './QuantIcon.vue'
import MarketChart from './MarketChart.vue'

defineProps({ stocks: Array, isDark: Boolean })
const emit = defineEmits(['stock'])
const input = ref('600519')
const period = ref('day')
const market = shallowRef(null)
const loading = ref(false)
const error = ref('')
const showMA = ref(true)
const showBoll = ref(true)
const price = computed(() => market.value.points.at(-1).close)
const change = computed(() => price.value - market.value.prev_close)
const volume = computed(() => period.value === 'day'
  ? market.value.points.at(-1).volume_hand
  : market.value.points.reduce((sum, p) => sum + p.volume_hand, 0))

function signed(value) {
  return (value > 0 ? '+' : '') + value.toFixed(2)
}

async function query(code, nextPeriod = period.value) {
  if (loading.value) return
  input.value = code.trim()
  period.value = nextPeriod
  loading.value = true
  error.value = ''
  market.value = null
  emit('stock', '')
  try {
    const data = await fetchMarket(input.value, nextPeriod)
    market.value = data
    emit('stock', data.code)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(() => query(input.value))
</script>

<template>
  <section aria-label="个股行情" class="tabular-nums">
    <div class="flex flex-wrap items-center gap-x-6 gap-y-3 mb-4">
      <form class="flex items-center gap-2 pl-3 pr-1.5 py-1.5 w-full sm:w-80 rounded-xl border bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 focus-within:!border-indigo-400"
        @submit.prevent="query(input)">
        <QuantIcon variant="search" :loading="loading" :size="19" />
        <input v-model="input" required maxlength="16" aria-label="股票代码" :disabled="loading" autocomplete="off"
          class="bg-transparent min-w-0 flex-1 text-sm outline-none" placeholder="输入 6 位股票代码" @focus="$event.target.select()" />
        <button :disabled="loading || !input.trim()" class="rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium px-4 py-1.5 transition disabled:opacity-60">
          {{ loading ? '查询中' : '查行情' }}
        </button>
      </form>
      <div class="grid grid-cols-3 w-full sm:flex sm:flex-wrap sm:w-auto gap-x-4 gap-y-2 text-[13px] text-slate-500 dark:text-slate-400">
        <button v-for="stock in stocks" :key="stock.code" :disabled="loading" class="hover:text-indigo-500 dark:hover:text-indigo-300 transition-colors"
          :class="market?.code === stock.code && 'text-indigo-600 dark:text-indigo-300 font-semibold'"
          @click="query(stock.code)">{{ stock.name }}</button>
      </div>
    </div>

    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0f1523] overflow-hidden">
      <div v-if="market" class="px-4 sm:px-6 py-5 flex flex-wrap items-center justify-between gap-5">
        <div class="flex items-center gap-4 sm:gap-8 flex-wrap">
          <div>
            <h1 class="text-xl sm:text-2xl font-semibold">{{ market.name }}</h1>
            <div class="text-xs text-slate-500 dark:text-slate-400 mt-1.5">{{ market.symbol }} · {{ market.board }}</div>
          </div>
          <div :class="change > 0 ? 'text-rose-500 dark:text-rose-400' : change < 0 ? 'text-emerald-600 dark:text-emerald-400' : ''">
            <div class="text-3xl sm:text-4xl leading-none font-semibold tracking-tight">{{ price.toFixed(2) }}</div>
            <div class="text-sm mt-1 font-medium">{{ signed(change) }}　{{ signed(change / market.prev_close * 100) }}%</div>
          </div>
        </div>
        <dl class="grid grid-cols-3 sm:grid-cols-6 gap-x-5 gap-y-3 lg:gap-x-9 w-full lg:w-auto">
          <div v-for="(value, label) in {
            '开盘': market.open.toFixed(2), '最高': market.high.toFixed(2), '最低': market.low.toFixed(2),
            '昨收': market.prev_close.toFixed(2), '成交量（手）': volume.toLocaleString('zh-CN'), '交易日': market.trade_date
          }" :key="label">
            <dt class="text-xs text-slate-500 dark:text-slate-400">{{ label }}</dt>
            <dd class="font-medium text-sm mt-1.5">{{ value }}</dd>
          </div>
        </dl>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3 border-y border-slate-100 dark:border-slate-800 text-sm">
        <div class="flex gap-1 rounded-lg p-1 bg-slate-100 dark:bg-slate-800/80">
          <button v-for="(label, key) in { day: '日 K', minute: '分时' }" :key="key" class="px-4 py-1 rounded-md font-medium transition"
            :aria-pressed="period === key" :disabled="loading || !input.trim()"
            :class="period === key ? 'bg-white shadow-sm text-indigo-600 dark:bg-slate-700 dark:text-white' : 'text-slate-500 dark:text-slate-400 hover:text-indigo-400'"
            @click="query(market?.code || input, key)">{{ label }}</button>
        </div>
        <div class="flex flex-wrap items-center gap-3 sm:gap-5 text-xs sm:text-sm accent-indigo-500">
          <label class="flex gap-1.5 items-center cursor-pointer"><input v-model="showMA" type="checkbox" />MA 均线</label>
          <label class="flex gap-1.5 items-center cursor-pointer"><input v-model="showBoll" type="checkbox" />BOLL 布林带</label>
        </div>
      </div>

      <MarketChart v-if="market" :market="market" :is-dark="isDark" :show-ma="showMA" :show-boll="showBoll" />
      <div v-else class="min-h-96 grid place-content-center gap-4 justify-items-center text-sm px-5 text-center" role="status">
        <template v-if="loading"><QuantIcon :size="32" loading />正在获取 {{ input }} 行情…</template>
        <template v-else>
          <p>{{ error }}</p>
          <button class="text-indigo-500 dark:text-indigo-300" :disabled="!input.trim()" @click="query(input)">重新查询</button>
        </template>
      </div>
      <div v-if="market" class="flex flex-wrap justify-between gap-2 text-xs px-4 sm:px-6 py-3 border-t border-slate-100 dark:border-slate-800 text-slate-500 dark:text-slate-400">
        <span>{{ market.source }} · {{ period === 'day' ? '不复权' : '1 分钟 · 截至 ' + market.points.at(-1).time }} · 行情可能延迟</span>
        <span v-if="period === 'day'"><span class="text-amber-500">◆</span> 放量日 · 成交量达到此前 5 日均量的 2 倍</span>
        <span v-else>成交量按分钟统计，含开盘集合竞价</span>
      </div>
    </div>
  </section>
</template>
