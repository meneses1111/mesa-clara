export type Channel = 'all' | 'room' | 'delivery' | 'pickup'
export type Sort = 'units' | 'revenue'
export interface Filters {
  start: string
  end: string
  channel: Channel
  sort: Sort
}

export interface Order {
  id: number
  placed_at: string
  channel: Exclude<Channel, 'all'>
  declared_cop: number
  lines_cop: number
  difference_cop: number
}

export interface OrderDetail extends Order {
  lines: { line_number: number; name: string; quantity: number; unit_cop: number; subtotal_cop: number }[]
}

export interface DailySales {
  day: string
  sales_cop: number
}

export interface Report {
  filters: Filters
  summary: {
    sales_cop: number
    orders: number
    average_cop: number
    void_orders: number
    lines_cop: number
    difference_cop: number
    mismatches: number
  }
  daily: DailySales[]
  ranking: { id: number; name: string; category: string; units: number; revenue_cop: number }[]
  orders: Order[]
}

export const defaultFilters: Filters = { start: '2026-11-24', end: '2026-11-30', channel: 'all', sort: 'units' }
export const channelNames: Record<Channel, string> = {
  all: 'Todos los canales', room: 'En salón', delivery: 'A domicilio', pickup: 'Para recoger',
}

export function reportUrl(path: string, filters: Filters) {
  const query = new URLSearchParams({ ...filters })
  return `/api/${path}?${query}`
}

export async function get<T>(path: string, filters: Filters, signal: AbortSignal): Promise<T> {
  const response = await fetch(reportUrl(path, filters), { signal, cache: 'no-store' })
  if (!response.ok) throw new Error(String(response.status))
  return response.json() as Promise<T>
}
