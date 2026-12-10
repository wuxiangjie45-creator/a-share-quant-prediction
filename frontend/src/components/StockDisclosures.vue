<script setup>
import { ref } from 'vue'
import { fetchDisclosures } from '../api/stock'

const props = defineProps({
  stockCode: { type: String, default: '' },
})

const query = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)
const showRaw = ref(false)

async function search(selectedCode) {
  if (selectedCode) query.value = selectedCode
  const input = query.value.trim()
  if (!input || loading.value) return

  loading.value = true
  error.value = ''
  result.value = null
  showRaw.value = false
  try {
    result.value = await fetchDisclosures(input)
  } catch (err) {
    error.value = err.code === 'REQUEST_TIMEOUT'
      ? '公告查询超时，请稍后重试。'
      : err.message || '公告查询失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section
    id="stock-disclosures"
    aria-labelledby="disclosure-heading"
    class="mt-7 scroll-mt-5 rounded-3xl border border-slate-200/80 dark:border-white/10 bg-white/85 dark:bg-slate-900/65 backdrop-blur-xl p-5 sm:p-6 shadow-sm"
  >
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 id="disclosure-heading" class="text-xl font-semibold text-slate-900 dark:text-slate-100">上市公司公告</h2>
        <p class="mt-1 text-sm text-slate-500 dark:text-slate-400">场外信息 · {{ result?.source || '巨潮资讯网' }}</p>
      </div>
      <button
        v-if="props.stockCode && props.stockCode !== query"
        type="button"
        :disabled="loading"
        class="rounded-lg border border-indigo-400/30 px-3 py-1.5 text-sm text-indigo-700 dark:text-indigo-200 hover:bg-indigo-500/10 disabled:opacity-50"
        @click="search(props.stockCode)"
      >
        查询当前标的 {{ props.stockCode }}
      </button>
    </div>

    <form class="mt-5 flex flex-wrap items-end gap-2" @submit.prevent="search()">
      <label class="min-w-0 flex-1 basis-48 text-sm font-medium text-slate-700 dark:text-slate-200">
        股票代码或关键词
        <input
          v-model="query"
          type="text"
          required
          maxlength="80"
          autocomplete="off"
          spellcheck="false"
          placeholder="例如 300750、宁德时代、业绩预告"
          class="mt-1.5 block w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-slate-900 outline-none placeholder:text-slate-500 focus:border-indigo-400 dark:border-white/10 dark:bg-slate-950/50 dark:text-slate-100 dark:focus:border-indigo-400"
        />
      </label>
      <button
        type="submit"
        :disabled="loading || !query.trim()"
        class="shrink-0 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-indigo-500 disabled:opacity-60"
      >
        {{ loading ? '查询中…' : '查询公告' }}
      </button>
    </form>

    <p v-if="loading" role="status" class="mt-4 text-sm text-slate-600 dark:text-slate-300">正在获取并清洗公告…</p>
    <p v-else-if="error" role="alert" class="mt-4 rounded-xl bg-rose-500/10 px-3 py-2 text-sm text-rose-700 dark:text-rose-200">{{ error }}</p>

    <div v-else-if="result" class="mt-5 border-t border-slate-200 pt-4 dark:border-white/10">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <p role="status" class="text-sm text-slate-600 dark:text-slate-300">
          <strong class="font-semibold text-slate-900 dark:text-slate-100">{{ result.query }}</strong>
          · 抓取 {{ result.fetched_count }} 条 · 清洗去重后 {{ result.items.length }} 条 · 本次新增 {{ result.saved_count }} 条
        </p>
        <div v-if="result.items.length" role="group" aria-label="公告展示方式" class="flex rounded-lg bg-slate-100 p-0.5 dark:bg-slate-950/70">
          <button
            type="button"
            :aria-pressed="!showRaw"
            class="rounded-md px-3 py-1.5 text-xs font-medium text-slate-600 aria-pressed:bg-white aria-pressed:text-indigo-700 aria-pressed:shadow-sm dark:text-slate-300 dark:aria-pressed:bg-slate-800 dark:aria-pressed:text-indigo-200"
            @click="showRaw = false"
          >
            清洗后数据
          </button>
          <button
            type="button"
            :aria-pressed="showRaw"
            class="rounded-md px-3 py-1.5 text-xs font-medium text-slate-600 aria-pressed:bg-white aria-pressed:text-indigo-700 aria-pressed:shadow-sm dark:text-slate-300 dark:aria-pressed:bg-slate-800 dark:aria-pressed:text-indigo-200"
            @click="showRaw = true"
          >
            原始数据
          </button>
        </div>
      </div>

      <p v-if="!result.items.length" class="mt-4 text-sm text-slate-500 dark:text-slate-400">未找到匹配公告。可以尝试其他股票代码或关键词。</p>

      <div v-else-if="showRaw" class="mt-3 divide-y divide-slate-200 dark:divide-white/10">
        <details v-for="(item, index) in result.items" :key="item.id" :open="index === 0" class="py-3">
          <summary class="cursor-pointer break-words text-sm leading-6 text-slate-700 hover:text-indigo-700 dark:text-slate-200 dark:hover:text-indigo-200">
            {{ item.title }}
          </summary>
          <div v-if="item.raw_text" class="mt-2 text-xs text-slate-600 dark:text-slate-300">
            PDF 首页提取片段
            <pre class="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-100 p-3 leading-5 dark:bg-slate-950/70">{{ item.raw_text }}</pre>
          </div>
          <p class="mt-2 text-xs text-slate-600 dark:text-slate-300">公告源记录（JSON）</p>
          <pre class="mt-2 max-h-96 overflow-auto whitespace-pre-wrap break-all rounded-xl bg-slate-100 p-3 text-xs leading-5 text-slate-700 dark:bg-slate-950/70 dark:text-slate-200">{{ JSON.stringify(item.raw, null, 2) }}</pre>
        </details>
      </div>

      <ul v-else class="mt-3 divide-y divide-slate-200 dark:divide-white/10">
        <li v-for="item in result.items" :key="item.id" class="flex flex-wrap justify-between gap-x-3 gap-y-2 py-3">
          <div class="min-w-0 flex-1 basis-64">
            <div class="flex flex-wrap gap-x-2 text-xs text-slate-500 dark:text-slate-400">
              <span class="font-mono tabular-nums">{{ item.stock_code }}</span>
              <span>{{ item.stock_name }}</span>
              <time :datetime="item.published_date">{{ item.published_date }}</time>
            </div>
            <h3 class="mt-1 break-words text-sm font-medium leading-6 text-slate-900 dark:text-slate-100">{{ item.title }}</h3>
            <details v-if="item.text && item.text !== item.title" class="mt-1 text-sm text-slate-600 dark:text-slate-300">
              <summary class="cursor-pointer text-xs text-indigo-700 dark:text-indigo-200">查看清洗后的正文片段</summary>
              <p class="mt-2 whitespace-pre-wrap break-words leading-6">{{ item.text }}</p>
            </details>
          </div>
          <a
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
            class="self-start rounded-lg border border-indigo-400/30 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-500/10 dark:text-indigo-200"
            :aria-label="`打开原文 PDF：${item.title}`"
          >
            原文 PDF ↗
          </a>
        </li>
      </ul>
    </div>
  </section>
</template>
