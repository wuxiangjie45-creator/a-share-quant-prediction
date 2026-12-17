<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({ market: Object, isDark: Boolean, showMa: Boolean, showBoll: Boolean })
const el = ref(null)
const { points, period } = props.market
const daily = period === 'day'
const latest = points.at(-1)
const up = '#ef5366'
const down = '#12ad86'
const lines = computed(() => {
  const list = []
  if (props.showMa) {
    list.push(['ma5', 'MA5', props.isDark ? '#ffbf55' : '#c5780a'], ['ma10', 'MA10', '#ac79f8'])
  }
  if (props.showMa || props.showBoll) {
    list.push(['ma20', props.showBoll ? '中轨 MA20' : 'MA20', props.isDark ? '#65d8ed' : '#008a9e'])
  }
  if (props.showBoll) {
    list.push(['boll_upper', '上轨', '#6899f5'], ['boll_lower', '下轨', '#6899f5'])
  }
  return list
})
let chart
let observer

function tooltip(params) {
  const i = params[0].dataIndex
  const p = points[i]
  const rows = daily
    ? [['开盘', p.open], ['收盘', p.close], ['最高', p.high], ['最低', p.low]]
    : [['成交价', p.close]]
  for (const [key, name] of lines.value) rows.push([name, p[key]])
  const values = rows.map(([key, value]) => key + '　' + (value?.toFixed(2) ?? '—'))
  return [p.time, ...values, '成交量　' + p.volume_hand.toLocaleString('zh-CN') + ' 手' + (p.volume_spike ? ' ◆ 放量' : '')].join('\n')
}

function render() {
  const muted = props.isDark ? '#93a4bf' : '#64748b'
  const gridColor = props.isDark ? '#222e41' : '#e8edf5'
  const dates = points.map(p => p.time)
  const zoom = chart.getOption()?.dataZoom?.[0]
  const grids = { left: 67, right: 24 }
  const price = daily ? {
    type: 'candlestick', name: '日 K',
    data: points.map(p => [p.open, p.close, p.low, p.high]),
    itemStyle: { color: up, color0: down, borderColor: up, borderColor0: down },
  } : {
    type: 'line', name: '成交价', data: points.map(p => p.close),
    showSymbol: false, lineStyle: { width: 2 }, color: props.isDark ? '#e5edf9' : '#334155',
  }
  chart.setOption({
    animation: false,
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'cross' }, confine: true,
      renderMode: 'richText', formatter: tooltip,
      backgroundColor: props.isDark ? '#151f32' : '#fff', borderColor: gridColor,
      textStyle: { fontSize: 12, color: props.isDark ? '#eef2ff' : '#1e293b' },
    },
    axisPointer: { link: [{ xAxisIndex: 'all' }], label: { show: false } },
    grid: [{ ...grids, top: 12, height: '58%' }, { ...grids, top: '68%', bottom: 64 }],
    xAxis: [0, 1].map(gridIndex => ({
      gridIndex, type: 'category', data: dates, boundaryGap: true,
      axisLine: { lineStyle: { color: gridColor } }, axisTick: { show: false },
      axisLabel: {
        show: gridIndex === 1, color: muted, fontSize: 11, hideOverlap: true, showMaxLabel: true,
        formatter: value => daily ? value.slice(5) : value,
      },
    })),
    yAxis: [0, 1].map(gridIndex => ({
      gridIndex, type: 'value', scale: !gridIndex, splitNumber: gridIndex ? 2 : 5,
      axisLabel: {
        color: muted, fontSize: 11,
        formatter: value => gridIndex ? (value >= 10000 ? +(value / 10000).toFixed(1) + '万' : value) : value.toFixed(2),
      },
      splitLine: { lineStyle: { color: gridColor } },
    })),
    dataZoom: ['inside', 'slider'].map(type => ({
      type, xAxisIndex: [0, 1], minValueSpan: Math.min(9, points.length - 1),
      start: zoom?.start ?? (daily ? Math.max(0, 100 - 6000 / points.length) : 0),
      end: zoom?.end ?? 100, height: 21, bottom: 6, showDetail: false, brushSelect: false,
      borderColor: gridColor, fillerColor: 'rgba(99, 102, 241, .17)', backgroundColor: gridColor,
      handleStyle: { color: muted, borderWidth: 0 }, moveHandleSize: 0,
    })),
    series: [
      price,
      ...lines.value.map(([key, name, color]) => ({
        name, type: 'line', showSymbol: false, data: points.map(p => p[key]),
        color, lineStyle: { width: 1.35, type: key.startsWith('boll') ? 'dashed' : 'solid' },
      })),
      {
        name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, barWidth: '65%',
        data: points.map((p, i) => ({
          value: p.volume_hand,
          itemStyle: { color: p.close >= (p.open ?? points[i - 1]?.close ?? props.market.prev_close) ? up : down },
        })),
        markPoint: {
          symbol: 'diamond', symbolSize: 10, symbolOffset: [0, -8], label: { show: false },
          itemStyle: { color: '#f59e0b' },
          data: points.filter(p => p.volume_spike).map(p => ({ coord: [p.time, p.volume_hand] })),
        },
      },
    ],
  }, true)
}

onMounted(() => {
  chart = echarts.init(el.value)
  render()
  observer = new ResizeObserver(() => chart.resize())
  observer.observe(el.value)
})
watch(() => [props.isDark, props.showMa, props.showBoll], render)
onBeforeUnmount(() => {
  observer.disconnect()
  chart.dispose()
})
</script>

<template>
  <div class="px-1 sm:px-3 pb-2">
    <div class="flex flex-wrap gap-x-4 gap-y-1.5 px-3 pt-3 pb-1 text-xs font-medium">
      <span class="text-slate-500 dark:text-slate-400">{{ daily ? '日 K' : '分时' }} · 元</span>
      <span v-for="[key, label, color] in lines" :key="key" :style="{ color }">
        {{ label }}　{{ latest[key]?.toFixed(2) ?? '—' }}
      </span>
    </div>
    <div class="relative">
      <div ref="el" role="img" :aria-label="market.name + (daily ? '日 K 线及成交量' : '分时走势及成交量')" class="w-full h-[clamp(390px,54vh,610px)]" />
      <span class="absolute left-[67px] top-[63%] -translate-y-1/4 text-xs text-slate-500 dark:text-slate-400 pointer-events-none">成交量（手）</span>
    </div>
  </div>
</template>
