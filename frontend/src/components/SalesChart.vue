<script setup lang="ts">
import { computed } from 'vue'
import type { DailySales } from '../api'
import { dayLabel, money, shortMoney } from '../format'

const props = defineProps<{ sales: DailySales[] }>()
const max = computed(() => Math.max(...props.sales.map(point => point.sales_cop), 0))
const ceiling = computed(() => {
  if (!max.value) return 1000
  const magnitude = 10 ** Math.floor(Math.log10(max.value))
  return Math.ceil(max.value / magnitude) * magnitude
})
const ticks = computed(() => [1, 0.75, 0.5, 0.25, 0].map(fraction => ceiling.value * fraction))

function showLabel(index: number) {
  return index === props.sales.length - 1 || index % Math.ceil(props.sales.length / 7) === 0
}
</script>

<template>
  <p v-if="!max" class="empty chart-empty">No hay ventas en este periodo.</p>
  <div v-else class="chart" role="group" aria-label="Ventas por día">
    <div class="chart-axis" aria-hidden="true">
      <span v-for="tick in ticks" :key="tick">{{ shortMoney(tick) }}</span>
    </div>
    <div class="chart-plot">
      <div class="chart-grid" aria-hidden="true"><i v-for="tick in ticks" :key="tick"></i></div>
      <div class="chart-cols" :style="{ '--columns': sales.length }">
        <div
          v-for="(point, index) in sales" :key="point.day" class="chart-col"
          :title="`${dayLabel(point.day)} · ${money(point.sales_cop)}`"
        >
          <span class="sr-only">{{ dayLabel(point.day) }}, {{ money(point.sales_cop) }}</span>
          <div
            class="bar" :class="{ peak: point.sales_cop === max }" aria-hidden="true"
            :style="{ height: `${point.sales_cop / ceiling * 100}%` }"
          ></div>
          <span v-if="showLabel(index)" class="bar-label" aria-hidden="true">{{ dayLabel(point.day) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
