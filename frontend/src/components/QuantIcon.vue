<script setup>
defineProps({
  size: {
    type: Number,
    default: 28,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  variant: {
    type: String,
    default: 'brand', // 'brand' | 'search' | 'signal'
  },
})

const uid = `aurora-grad-${Math.random().toString(36).slice(2, 9)}`
</script>

<template>
  <span
    class="inline-flex items-center justify-center shrink-0 select-none"
    :style="{ width: `${size}px`, height: `${size}px` }"
    aria-hidden="true"
  >
    <!-- 加载态：极光渐变圆环旋转指示器 -->
    <svg
      v-if="loading"
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      class="w-full h-full animate-spin"
    >
      <defs>
        <linearGradient :id="uid" x1="2" y1="2" x2="34" y2="34" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#4285F4" />
          <stop offset="50%" stop-color="#9B72CB" />
          <stop offset="100%" stop-color="#D96570" />
        </linearGradient>
      </defs>
      <circle
        cx="18"
        cy="18"
        r="14"
        stroke="currentColor"
        class="text-slate-200 dark:text-white/10"
        stroke-width="3.2"
      />
      <path
        d="M32 18a14 14 0 0 0-14-14"
        :stroke="`url(#${uid})`"
        stroke-width="3.2"
        stroke-linecap="round"
      />
    </svg>

    <!-- 搜索框图标：渐变检索放大镜 -->
    <svg
      v-else-if="variant === 'search'"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      class="w-full h-full"
    >
      <defs>
        <linearGradient :id="uid" x1="3" y1="3" x2="21" y2="21" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#4285F4" />
          <stop offset="52%" stop-color="#9B72CB" />
          <stop offset="100%" stop-color="#D96570" />
        </linearGradient>
      </defs>
      <circle cx="11" cy="11" r="6.8" :stroke="`url(#${uid})`" stroke-width="2.1" />
      <path d="M16.2 16.2L20.5 20.5" :stroke="`url(#${uid})`" stroke-width="2.1" stroke-linecap="round" />
    </svg>

    <!-- 信号卡片图标：量化多因子脉冲柱 -->
    <svg
      v-else-if="variant === 'signal'"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      class="w-full h-full"
    >
      <defs>
        <linearGradient :id="uid" x1="3" y1="20" x2="21" y2="4" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#4285F4" />
          <stop offset="50%" stop-color="#9B72CB" />
          <stop offset="100%" stop-color="#D96570" />
        </linearGradient>
      </defs>
      <rect x="3.5" y="12" width="3.5" height="8" rx="1.4" :fill="`url(#${uid})`" />
      <rect x="10.25" y="7.5" width="3.5" height="12.5" rx="1.4" :fill="`url(#${uid})`" />
      <rect x="17" y="4" width="3.5" height="16" rx="1.4" :fill="`url(#${uid})`" />
    </svg>

    <!-- 品牌主图标：量化折线上升棱镜标 -->
    <svg
      v-else
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      class="w-full h-full"
    >
      <defs>
        <linearGradient :id="uid" x1="8" y1="56" x2="56" y2="8" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#4285F4" />
          <stop offset="48%" stop-color="#9B72CB" />
          <stop offset="84%" stop-color="#D96570" />
          <stop offset="100%" stop-color="#F49C46" />
        </linearGradient>
      </defs>
      <rect
        x="5"
        y="5"
        width="54"
        height="54"
        rx="15"
        :stroke="`url(#${uid})`"
        stroke-width="3.5"
        fill="currentColor"
        class="text-indigo-500/[0.06] dark:text-white/[0.03]"
      />
      <path
        d="M16 42L27 30.5L35.5 36.5L48 20.5"
        :stroke="`url(#${uid})`"
        stroke-width="4.5"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <path
        d="M39.5 20.5H48V29"
        :stroke="`url(#${uid})`"
        stroke-width="4.5"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </svg>
  </span>
</template>
