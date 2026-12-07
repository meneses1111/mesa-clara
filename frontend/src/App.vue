<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { channelNames, defaultFilters, get, reportUrl } from './api'
import type { Filters, OrderDetail, Report, Sort } from './api'
import SalesChart from './components/SalesChart.vue'
import { dayLabel, money, orderTime } from './format'

const filters = ref<Filters>({ ...defaultFilters })
const report = ref<Report | null>(null)
const loading = ref(false)
const reportError = ref('')
const mismatchesOnly = ref(false)
const detailDialog = ref<HTMLDialogElement | null>(null)
const detail = ref<OrderDetail | null>(null)
const detailError = ref(false)
const activeOrderId = ref<number | null>(null)
let reportRequest: AbortController | undefined
let detailRequest: AbortController | undefined

const summary = computed(() => report.value?.summary)
const currentRange = computed(() => report.value?.filters ?? defaultFilters)
const orders = computed(() => {
  const rows = report.value?.orders ?? []
  return mismatchesOnly.value ? rows.filter(order => order.difference_cop !== 0) : rows
})

async function loadReport(next: Filters = filters.value) {
  reportRequest?.abort()
  const controller = new AbortController()
  reportRequest = controller
  loading.value = true
  reportError.value = ''
  try {
    report.value = await get<Report>('report', { ...next }, controller.signal)
  } catch (error) {
    if (!controller.signal.aborted) {
      reportError.value = error instanceof Error && error.message === '422'
        ? 'Comprueba que las fechas formen un rango válido de hasta 92 días.'
        : 'No se pudo cargar el informe. Vuelve a aplicar los filtros.'
    }
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}

function usePeriod(month: boolean) {
  filters.value = { ...filters.value, start: month ? '2026-11-01' : defaultFilters.start, end: defaultFilters.end }
  void loadReport()
}

function changeSort(sort: Sort) {
  if (!report.value || loading.value) return
  filters.value.sort = sort
  void loadReport({ ...report.value.filters, sort })
}

async function openDetail(id: number) {
  if (!report.value || !detailDialog.value) return
  detailRequest?.abort()
  const controller = new AbortController()
  detailRequest = controller
  activeOrderId.value = id
  detail.value = null
  detailError.value = false
  if (!detailDialog.value.open) detailDialog.value.showModal()
  try {
    detail.value = await get<OrderDetail>(`orders/${id}`, report.value.filters, controller.signal)
  } catch {
    if (!controller.signal.aborted) detailError.value = true
  }
}

function closeDetail() {
  detailRequest?.abort()
  activeOrderId.value = null
  detail.value = null
  detailError.value = false
}

onMounted(loadReport.bind(null, defaultFilters))
onUnmounted(() => {
  reportRequest?.abort()
  detailRequest?.abort()
})
</script>

<template>
  <a class="skip" href="#resumen">Ir al contenido</a>
  <div class="app">
    <aside class="sidebar">
      <a href="#resumen" class="identity">
        <span class="brand-icon" aria-hidden="true"><i></i><b></b></span>
        <span>Mesa Clara<small>Ventas del restaurante</small></span>
      </a>
      <nav aria-label="Secciones">
        <a href="#resumen"><span aria-hidden="true" class="nav-icon">▤</span>Resumen</a>
        <a href="#platos"><span aria-hidden="true" class="nav-icon">▥</span>Platos</a>
        <a href="#conciliacion"><span aria-hidden="true" class="nav-icon">✓</span>Conciliación</a>
      </nav>
      <div class="sidebar-foot">
        <small>Moneda COP · Hora de Colombia</small>
        <a href="/docs">Documentación API <span aria-hidden="true">↗</span></a>
      </div>
    </aside>

    <main id="resumen" tabindex="-1" class="main">
      <header class="topbar"><span>Restaurante <b aria-hidden="true">/</b> Ventas</span><span class="demo"><i></i> Datos ficticios</span></header>
      <div class="content">
        <header class="page-title">
          <div><h1>Resumen de ventas</h1><p>Revisa tus ingresos, los platos más vendidos y los pedidos con diferencias.</p></div>
          <span v-if="report" class="period">{{ dayLabel(currentRange.start) }} – {{ dayLabel(currentRange.end) }}, {{ currentRange.end.slice(0, 4) }}</span>
        </header>

        <form class="card filters" aria-label="Filtros del informe" @submit.prevent="loadReport()">
          <label>Desde<input v-model="filters.start" type="date" required /></label>
          <label>Hasta<input v-model="filters.end" type="date" required /></label>
          <label>Canal<select v-model="filters.channel"><option v-for="(name, id) in channelNames" :key="id" :value="id">{{ name }}</option></select></label>
          <button type="submit" class="button primary" :disabled="loading">Aplicar filtros</button>
          <div class="presets">
            <button type="button" class="text-button" @click="usePeriod(false)">Última semana</button>
            <button type="button" class="text-button" @click="usePeriod(true)">Mes demo</button>
          </div>
        </form>
        <p v-if="reportError" role="alert" class="notice">{{ reportError }}</p>
        <p v-if="loading && !report" role="status" class="empty">Cargando las ventas…</p>

        <template v-if="report && summary">
          <section class="metrics" aria-label="Indicadores de ventas">
            <article class="metric total"><span class="metric-label">Ventas finalizadas</span><strong>{{ money(summary.sales_cop) }}</strong><small>Valor registrado en pedidos</small></article>
            <article class="metric"><span class="metric-label">Pedidos finalizados</span><strong>{{ summary.orders }}</strong><small>{{ summary.void_orders }} anulados fuera del total</small></article>
            <article class="metric"><span class="metric-label">Ticket promedio</span><strong>{{ money(summary.average_cop) }}</strong><small>Por pedido finalizado</small></article>
            <article class="metric"><span class="metric-label">Por revisar</span><strong>{{ summary.mismatches }}</strong><small>Pedidos con diferencias</small></article>
          </section>

          <div class="panels">
            <section class="card sales-card">
              <header class="card-heading"><div><h2>Ventas por día</h2><p>{{ channelNames[currentRange.channel] }}</p></div><span class="legend"><i></i> Ventas COP</span></header>
              <SalesChart :sales="report.daily" />
            </section>
            <section id="platos" class="card ranking">
              <header class="card-heading"><div><h2>Platos más vendidos</h2><p>Unidades e ingresos por plato</p></div>
                <a class="button outline" :href="reportUrl('ranking.csv', currentRange)" download>Exportar CSV</a>
              </header>
              <div class="segmented" role="group" aria-label="Orden del ranking">
                <button type="button" :aria-pressed="currentRange.sort === 'units'" @click="changeSort('units')">Unidades</button>
                <button type="button" :aria-pressed="currentRange.sort === 'revenue'" @click="changeSort('revenue')">Ingresos</button>
              </div>
              <p v-if="!report.ranking.length" class="empty">Sin platos vendidos en este periodo.</p>
              <div v-else class="table-scroll">
                <table>
                  <thead><tr><th scope="col">Plato</th><th scope="col" class="number">Uds.</th><th scope="col" class="number">Ingresos</th></tr></thead>
                  <tbody><tr v-for="dish in report.ranking" :key="dish.id">
                    <th scope="row">{{ dish.name }}<small>{{ dish.category }}</small></th><td class="number">{{ dish.units }}</td><td class="number">{{ money(dish.revenue_cop) }}</td>
                  </tr></tbody>
                </table>
              </div>
            </section>
          </div>

          <section id="conciliacion" class="card reconcile">
            <header class="card-heading">
              <div><h2>Conciliación de pedidos</h2><p>Compara el total declarado con la suma de platos de cada pedido.</p></div>
              <label class="check-toggle"><input v-model="mismatchesOnly" type="checkbox" /> Solo diferencias</label>
            </header>
            <dl class="reconcile-totals">
              <div><dt>Total declarado</dt><dd>{{ money(summary.sales_cop) }}</dd></div>
              <div><dt>Total por renglones</dt><dd>{{ money(summary.lines_cop) }}</dd></div>
              <div><dt>Diferencia neta</dt><dd>{{ money(summary.difference_cop) }}</dd></div>
            </dl>
            <p v-if="!orders.length" class="empty">{{ mismatchesOnly ? 'Sin pedidos con diferencias.' : 'Sin pedidos finalizados.' }}</p>
            <div v-else class="table-scroll">
              <table>
                <thead><tr><th scope="col">Pedido</th><th scope="col">Fecha</th><th scope="col">Canal</th><th scope="col" class="number">Declarado</th><th scope="col" class="number">Por renglones</th><th scope="col" class="number">Diferencia</th><th scope="col">Detalle</th></tr></thead>
                <tbody><tr v-for="order in orders" :key="order.id">
                  <th scope="row">#{{ order.id }}</th>
                  <td><time :datetime="order.placed_at">{{ orderTime(order.placed_at) }}</time></td>
                  <td>{{ channelNames[order.channel] }}</td>
                  <td class="number">{{ money(order.declared_cop) }}</td>
                  <td class="number">{{ money(order.lines_cop) }}</td>
                  <td class="number"><span v-if="order.difference_cop !== 0" class="difference">{{ money(order.difference_cop) }}</span><span v-else>Cuadra</span></td>
                  <td><button type="button" class="text-button" :aria-label="`Ver detalle del pedido ${order.id}`" @click="openDetail(order.id)">Ver detalle <span aria-hidden="true">↗</span></button></td>
                </tr></tbody>
              </table>
            </div>
            <footer v-if="report.orders.length < summary.orders" class="table-foot">Se muestran hasta 50 pedidos, con las diferencias primero.</footer>
          </section>
        </template>
      </div>
    </main>
  </div>

  <dialog ref="detailDialog" aria-labelledby="detail-title" @close="closeDetail">
    <header class="card-heading">
      <div><h2 id="detail-title">Pedido #{{ activeOrderId }}</h2><p v-if="detail">{{ channelNames[detail.channel] }} · {{ orderTime(detail.placed_at) }}</p></div>
      <form method="dialog"><button type="submit" class="button outline" autofocus>Cerrar</button></form>
    </header>
    <p v-if="detailError" role="alert" class="empty">No se pudo obtener el detalle de este pedido.</p>
    <p v-else-if="!detail" role="status" class="empty">Cargando detalle…</p>
    <template v-else>
      <div class="table-scroll"><table>
        <thead><tr><th scope="col">Plato</th><th scope="col" class="number">Cantidad</th><th scope="col" class="number">Unitario</th><th scope="col" class="number">Subtotal</th></tr></thead>
        <tbody><tr v-for="line in detail.lines" :key="line.line_number">
          <th scope="row">{{ line.name }}</th><td class="number">{{ line.quantity }}</td><td class="number">{{ money(line.unit_cop) }}</td><td class="number">{{ money(line.subtotal_cop) }}</td>
        </tr></tbody>
      </table></div>
      <dl class="reconcile-totals">
        <div><dt>Declarado</dt><dd>{{ money(detail.declared_cop) }}</dd></div>
        <div><dt>Por renglones</dt><dd>{{ money(detail.lines_cop) }}</dd></div>
        <div><dt>Diferencia</dt><dd>{{ money(detail.difference_cop) }}</dd></div>
      </dl>
    </template>
  </dialog>
</template>
