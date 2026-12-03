<script setup>
import { computed } from 'vue'
import QuantIcon from './QuantIcon.vue'

const props = defineProps({
  signal: {
    type: Object,
    required: true,
  },
  meta: {
    type: Object,
    required: true,
  },
})

const badgeClass = computed(() => {
  if (props.signal.direction === 'bullish') {
    return 'bg-rose-500/12 text-rose-600 dark:text-rose-300 border-rose-500/30'
  }
  if (props.signal.direction === 'bearish') {
    return 'bg-emerald-500/12 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'
  }
  return 'bg-indigo-500/12 text-indigo-600 dark:text-indigo-300 border-indigo-500/30'
})

const returnColorClass = computed(() => {
  if (props.signal.expected_return_5d_pct > 0) return 'text-rose-500 dark:text-rose-400'
  if (props.signal.expected_return_5d_pct < 0) return 'text-emerald-600 dark:text-emerald-400'
  return 'text-slate-600 dark:text-slate-300'
})
</script>

<template>
  <div
    class="relative overflow-hidden rounded-3xl border border-indigo-300/50 dark:border-purple-400/25 bg-white/90 dark:bg-slate-900/75 backdrop-blur-xl p-5 sm:p-6 shadow-sm flex flex-col justify-between"
  >
    <!-- 顶部极光柔光装饰 -->
    <div
      class="pointer-events-none absolute -top-20 -right-20 w-52 h-52 rounded-full blur-3xl opacity-30 dark:opacity-35"
      style="background: radial-gradient(circle, #9b72cb 0%, #4285f4 55%, transparent 100%)"
    />

    <div>
      <!-- 卡片标题栏 -->
      <div class="flex items-center justify-between gap-2 mb-4">
        <div class="flex items-center gap-2">
          <QuantIcon :size="20" variant="signal" />
          <h3 class="text-base sm:text-lg font-semibold aurora-gradient-text">
            多因子量化信号摘要
          </h3>
        </div>
        <span
          class="text-xs font-medium px-2.5 py-1 rounded-full border"
          :class="badgeClass"
        >
          {{ signal.direction_label }}
        </span>
      </div>

      <!-- 核心预测指标双栏 -->
      <div class="grid grid-cols-2 gap-3 mb-4">
        <div class="rounded-2xl bg-slate-100/80 dark:bg-white/[0.04] p-3.5 border border-slate-200/60 dark:border-white/5">
          <div class="text-xs text-slate-500 dark:text-slate-400">5 日预期变动</div>
          <div class="text-xl font-bold font-mono mt-1" :class="returnColorClass">
            {{ signal.expected_return_5d_pct >= 0 ? '+' : '' }}{{ signal.expected_return_5d_pct.toFixed(2) }}%
          </div>
          <div class="text-[11px] text-slate-400 dark:text-slate-500 mt-0.5">
            区间 ¥{{ signal.target_range_5d[0].toFixed(2) }} ~ ¥{{ signal.target_range_5d[1].toFixed(2) }}
          </div>
        </div>

        <div class="rounded-2xl bg-slate-100/80 dark:bg-white/[0.04] p-3.5 border border-slate-200/60 dark:border-white/5">
          <div class="text-xs text-slate-500 dark:text-slate-400">信号置信度</div>
          <div class="text-xl font-bold font-mono mt-1 text-slate-900 dark:text-white">
            {{ signal.confidence }}<span class="text-sm font-normal opacity-75">%</span>
          </div>
          <div class="text-[11px] text-slate-400 dark:text-slate-500 mt-0.5">
            波动风险：{{ signal.risk_level }}
          </div>
        </div>
      </div>

      <!-- 多因子评分进度条 -->
      <div class="space-y-3 mb-4">
        <div
          v-for="factor in signal.factors"
          :key="factor.name"
          class="space-y-1"
        >
          <div class="flex items-center justify-between text-xs">
            <span class="font-medium text-slate-700 dark:text-slate-200">{{ factor.name }}</span>
            <span class="text-slate-500 dark:text-slate-400">
              {{ factor.tag }} · <strong class="font-mono text-slate-800 dark:text-slate-100">{{ factor.score }}</strong>
            </span>
          </div>
          <div class="h-1.5 w-full rounded-full bg-slate-200/80 dark:bg-white/10 overflow-hidden">
            <div
              class="h-full rounded-full transition-all duration-700"
              style="background: linear-gradient(90deg, #4285F4 0%, #9B72CB 60%, #D96570 100%)"
              :style="{ width: `${factor.score}%` }"
            />
          </div>
        </div>
      </div>

      <!-- 自然语言推演简评 -->
      <div
        class="rounded-2xl bg-gradient-to-br from-blue-500/[0.06] via-purple-500/[0.06] to-rose-500/[0.06] border border-purple-500/15 p-3.5 text-xs leading-relaxed text-slate-700 dark:text-slate-300"
      >
        {{ signal.rationale }}
      </div>
    </div>

    <!-- 底部数据溯源与 Mock 风险声明 -->
    <div class="mt-4 pt-3 border-t border-slate-200/70 dark:border-white/10 text-[11px] text-slate-400 dark:text-slate-500 space-y-1">
      <div class="flex items-center justify-between">
        <span>基准日：{{ meta.as_of_date }}</span>
        <span>窗口：{{ meta.history_window_days }}D → {{ meta.forecast_horizon_days }}D</span>
      </div>
      <p class="leading-normal text-amber-600/90 dark:text-amber-400/80">
        ⚠️ {{ meta.disclaimer }}
      </p>
    </div>
  </div>
</template>
