const formatter = new Intl.NumberFormat('es-CO', {
  style: 'currency', currency: 'COP', maximumFractionDigits: 0,
})
const compact = new Intl.NumberFormat('es-CO', { notation: 'compact', maximumFractionDigits: 1 })
const localDay = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'short', timeZone: 'UTC' })
const localTime = new Intl.DateTimeFormat('es-CO', {
  timeZone: 'America/Bogota', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
  hourCycle: 'h23',
})

export const money = (value: number) => formatter.format(value)
export const shortMoney = (value: number) => `$${compact.format(value)}`
export const dayLabel = (day: string) => localDay.format(new Date(`${day}T00:00:00Z`))
export const orderTime = (value: string) => localTime.format(new Date(value))
