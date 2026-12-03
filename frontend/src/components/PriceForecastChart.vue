<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  history: {
    type: Array,
    required: true,
  },
  forecast: {
    type: Array,
    required: true,
  },
  stockName: {
    type: String,
    default: '',
  },
  symbol: {
    type: String,
    default: '',
  },
  isDark: {
    type: Boolean,
    default: true,
  },
})

const chartEl = ref(null)
let chartInstance = null
let resizeObserver = null

function buildChartOption() {
  const histLen = props.history.length
  const futLen = props.forecast.length
  if (!histLen) return {}

  const allDates = [
    ...props.history.map((d) => d.date.slice(5)),
    ...props.forecast.map((d) => d.date.slice(5)),
  ]
  const fullDates = [
    ...props.history.map((d) => d.date),
    ...props.forecast.map((d) => d.date),
  ]

  // 历史实线序列：[c0, c1, ..., c_{n-1}, null, ...]
  const histSeriesData = [
    ...props.history.map((d) => d.close),
    ...new Array(futLen).fill(null),
  ]

  // 预测中枢虚线序列：从最后一个历史收盘点无缝衔接
  const lastHistClose = props.history[histLen - 1].close
  const predSeriesData = [
    ...new Array(histLen - 1).fill(null),
    lastHistClose,
    ...props.forecast.map((d) => d.predicted_close),
  ]

  // 构造置信区间多边形顶点：[xIndex, lower, upper]
  const bandAnchors = [
    { idx: histLen - 1, lower: lastHistClose, upper: lastHistClose },
    ...props.forecast.map((d, i) => ({
      idx: histLen + i,
      lower: d.lower_bound,
      upper: d.upper_bound,
    })),
  ]

  // 计算纵轴自适应留白范围，确保置信上下轨完整显示
  const allPriceValues = [
    ...props.history.map((d) => d.close),
    ...props.forecast.flatMap((d) => [d.predicted_close, d.lower_bound, d.upper_bound]),
  ]
  const minVal = Math.min(...allPriceValues)
  const maxVal = Math.max(...allPriceValues)
  const pad = Math.max((maxVal - minVal) * 0.16, maxVal * 0.01)
  const yMin = Number(Math.max(0, minVal - pad).toFixed(2))
  const yMax = Number((maxVal + pad).toFixed(2))

  const axisTextColor = props.isDark ? '#94A3B8' : '#64748B'
  const splitLineColor = props.isDark ? 'rgba(148, 163, 184, 0.10)' : 'rgba(100, 116, 139, 0.12)'
  const tooltipBg = props.isDark ? 'rgba(15, 23, 42, 0.92)' : 'rgba(255, 255, 255, 0.96)'
  const tooltipBorder = props.isDark ? 'rgba(155, 114, 203, 0.35)' : 'rgba(148, 163, 184, 0.35)'
  const tooltipText = props.isDark ? '#F1F5F9' : '#0F172A'

  return {
    backgroundColor: 'transparent',
    animationDuration: 650,
    animationEasing: 'cubicOut',
    grid: {
      top: 48,
      right: 22,
      bottom: 34,
      left: 58,
    },
    legend: {
      top: 6,
      right: 8,
      itemWidth: 16,
      itemHeight: 8,
      textStyle: {
        color: axisTextColor,
        fontSize: 12,
      },
      data: ['近20日历史收盘', '未来5日预测中枢', '预测波动区间'],
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: tooltipBg,
      borderColor: tooltipBorder,
      borderWidth: 1,
      padding: [10, 14],
      textStyle: {
        color: tooltipText,
        fontSize: 12,
      },
      axisPointer: {
        type: 'cross',
        lineStyle: {
          color: 'rgba(155, 114, 203, 0.55)',
          type: 'dashed',
        },
        crossStyle: {
          color: 'rgba(66, 133, 244, 0.4)',
        },
      },
      formatter: (params) => {
        const dataIndex = params?.[0]?.dataIndex ?? 0
        const dateStr = fullDates[dataIndex] || ''
        if (dataIndex < histLen) {
          const h = props.history[dataIndex]
          const isAnchor = dataIndex === histLen - 1
          return `
            <div style="font-weight:600;margin-bottom:6px;">${dateStr} ${isAnchor ? '<span style="color:#9B72CB;font-size:11px;">(最新收盘/预测起点)</span>' : ''}</div>
            <div style="display:flex;justify-content:space-between;gap:18px;">
              <span style="opacity:0.78;">历史收盘价</span>
              <span style="font-family:monospace;font-weight:600;color:#4285F4;">¥${h.close.toFixed(2)}</span>
            </div>
            <div style="display:flex;justify-content:space-between;gap:18px;margin-top:3px;">
              <span style="opacity:0.78;">当日成交量</span>
              <span style="font-family:monospace;">${(h.volume_hand / 10000).toFixed(2)} 万手</span>
            </div>
          `
        } else {
          const f = props.forecast[dataIndex - histLen]
          return `
            <div style="font-weight:600;margin-bottom:6px;">${dateStr} <span style="color:#D96570;font-size:11px;">(T+${dataIndex - histLen + 1} 预测)</span></div>
            <div style="display:flex;justify-content:space-between;gap:18px;">
              <span style="opacity:0.78;">预测中枢价</span>
              <span style="font-family:monospace;font-weight:600;color:#C084FC;">¥${f.predicted_close.toFixed(2)}</span>
            </div>
            <div style="display:flex;justify-content:space-between;gap:18px;margin-top:3px;">
              <span style="opacity:0.78;">波动参考区间</span>
              <span style="font-family:monospace;">¥${f.lower_bound.toFixed(2)} ~ ¥${f.upper_bound.toFixed(2)}</span>
            </div>
          `
        }
      },
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: allDates,
      axisLine: {
        lineStyle: { color: splitLineColor },
      },
      axisTick: { show: false },
      axisLabel: {
        color: axisTextColor,
        fontSize: 11,
        margin: 12,
      },
    },
    yAxis: {
      type: 'value',
      min: yMin,
      max: yMax,
      splitNumber: 5,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: {
        lineStyle: {
          color: splitLineColor,
          type: 'dashed',
        },
      },
      axisLabel: {
        color: axisTextColor,
        fontSize: 11,
        formatter: (v) => `¥${v}`,
      },
    },
    series: [
      {
        name: '预测波动区间',
        type: 'custom',
        silent: true,
        z: 1,
        renderItem: (params, api) => {
          if (params.dataIndex !== 0) return null
          const upperPts = bandAnchors.map((p) => api.coord([p.idx, p.upper]))
          const lowerPts = [...bandAnchors].reverse().map((p) => api.coord([p.idx, p.lower]))
          return {
            type: 'polygon',
            shape: {
              points: [...upperPts, ...lowerPts],
            },
            style: {
              fill: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
                { offset: 0, color: props.isDark ? 'rgba(155, 114, 203, 0.14)' : 'rgba(155, 114, 203, 0.12)' },
                { offset: 1, color: props.isDark ? 'rgba(217, 101, 112, 0.24)' : 'rgba(217, 101, 112, 0.20)' },
              ]),
              stroke: 'rgba(192, 132, 252, 0.25)',
              lineWidth: 1,
            },
          }
        },
        data: [0],
      },
      {
        name: '近20日历史收盘',
        type: 'line',
        smooth: 0.28,
        showSymbol: false,
        symbol: 'circle',
        symbolSize: 6,
        z: 3,
        lineStyle: {
          width: 2.8,
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#4285F4' },
            { offset: 1, color: '#7B68EE' },
          ]),
        },
        itemStyle: {
          color: '#4285F4',
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: props.isDark ? 'rgba(66, 133, 244, 0.24)' : 'rgba(66, 133, 244, 0.16)' },
            { offset: 1, color: 'rgba(66, 133, 244, 0.00)' },
          ]),
        },
        markLine: {
          silent: true,
          symbol: ['none', 'none'],
          label: {
            formatter: '预测分界',
            color: props.isDark ? '#C084FC' : '#7E22CE',
            fontSize: 11,
            position: 'insideEndTop',
          },
          lineStyle: {
            color: 'rgba(155, 114, 203, 0.45)',
            type: 'dashed',
            width: 1.2,
          },
          data: [{ xAxis: histLen - 1 }],
        },
        data: histSeriesData,
      },
      {
        name: '未来5日预测中枢',
        type: 'line',
        smooth: 0.28,
        symbol: 'circle',
        symbolSize: 6,
        z: 4,
        lineStyle: {
          width: 2.8,
          type: 'dashed',
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#9B72CB' },
            { offset: 1, color: '#D96570' },
          ]),
        },
        itemStyle: {
          color: '#D96570',
          borderColor: props.isDark ? '#0F172A' : '#FFFFFF',
          borderWidth: 1.5,
        },
        data: predSeriesData,
      },
    ],
  }
}

function renderChart() {
  if (!chartEl.value) return
  if (!chartInstance) {
    chartInstance = echarts.init(chartEl.value)
  }
  chartInstance.setOption(buildChartOption(), true)
}

onMounted(() => {
  renderChart()
  resizeObserver = new ResizeObserver(() => {
    chartInstance?.resize()
  })
  if (chartEl.value) {
    resizeObserver.observe(chartEl.value)
  }
})

watch(
  () => [props.history, props.forecast, props.isDark],
  () => {
    renderChart()
  },
  { deep: true },
)

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<template>
  <div
    class="rounded-3xl border border-slate-200/80 dark:border-white/10 bg-white/85 dark:bg-slate-900/65 backdrop-blur-xl p-5 sm:p-6 shadow-sm"
  >
    <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
      <div>
        <h3 class="text-base sm:text-lg font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-2">
          <span>历史走势与未来 5 日量化预测曲线</span>
          <span
            class="text-xs font-mono px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border border-indigo-500/20"
          >
            {{ symbol }}
          </span>
        </h3>
        <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
          实线为近 20 个交易日收盘序列，虚线及渐变扇形为未来 5 个交易日预测中枢与波动置信带（Mock 演示序列）
        </p>
      </div>
    </div>

    <div ref="chartEl" class="w-full h-[330px] sm:h-[360px]" />
  </div>
</template>
