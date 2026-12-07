# Mesa Clara

Panel de ventas para restaurantes con datos ficticios. Permite revisar ventas por periodo, ordenar platos por unidades o ingresos y conciliar los importes declarados con el detalle de cada pedido.

**Python 3.13 · FastAPI · Vue 3 · PostgreSQL 18**

[Requisitos](docs/requisitos.md) · [Arquitectura y reglas de conciliación](docs/arquitectura.md) · [Historial de versiones](CHANGELOG.md)

![Panel de ventas con indicadores, gráfica diaria y ranking de platos ficticios](docs/demo/resumen.png)

## Recorrido de demostración

1. Abre el panel con la semana del 24 al 30 de noviembre de 2026. Cambia el canal a **A domicilio** y aplica el filtro.
2. En el ranking, selecciona **Ingresos** y descarga el CSV. Se exportan los platos del informe filtrado en el orden seleccionado.
3. Vuelve a **Todos los canales**, activa **Solo diferencias** y [abre el pedido **#1543**](docs/demo/conciliacion.png). Su detalle explica una diferencia de $4.500 COP.

El panel usa pedidos de ejemplo y funciona contra su propia base PostgreSQL. Los importes se muestran en pesos colombianos y las fechas usan la hora de Colombia.

## Ejecutar en local

Necesitas Python 3.13, uv, Node.js 24 y PostgreSQL 18. Crea un rol y bases vacías para la aplicación y las pruebas. Los siguientes comandos usan una cuenta administradora de PostgreSQL.

```powershell
createuser -U postgres --pwprompt mesa
createdb -U postgres -O mesa mesa
createdb -U postgres -O mesa mesa_test
```

Desde la raíz del repositorio, instala las dependencias bloqueadas y compila el panel.

```powershell
uv sync --locked
npm ci --prefix frontend
npm run build --prefix frontend
```

Configura la conexión e inicia el servidor con PowerShell 7. Las migraciones se aplican al arrancar y cargan los datos de ejemplo en la base de este proyecto.

```powershell
$encodedPassword = [Uri]::EscapeDataString((Read-Host 'Contraseña del rol mesa' -MaskInput))
$env:MESA_DSN = "postgresql://mesa:${encodedPassword}@127.0.0.1:5432/mesa"
uv run --locked python backend/serve.py
```

Abre `http://127.0.0.1:8093/` para usar el panel y `http://127.0.0.1:8093/docs` para consultar el contrato OpenAPI. En otros sistemas, exporta `MESA_DSN` antes de iniciar Python.

## API

| Ruta | Uso |
| --- | --- |
| `GET /api/report` | Indicadores, ventas diarias, ranking y hasta 50 pedidos del periodo. |
| `GET /api/orders/{id}` | Renglones de un pedido finalizado dentro del filtro. |
| `GET /api/ranking.csv` | Descarga el ranking filtrado en UTF-8. |
| `GET /api/health` | Comprueba la conexión a PostgreSQL. |

Las tres rutas de informes aceptan `start`, `end`, `channel` y `sort`. Los canales válidos son `all`, `room`, `delivery` y `pickup`. El ranking se ordena por `units` o `revenue`. El máximo es de 92 días, incluyendo ambas fechas.

## Pruebas

Define `MESA_TEST_DSN` con la conexión a la base de pruebas. Las comprobaciones de backend verifican fechas, anulaciones, diferencias compensadas, detalle y CSV. Playwright prueba filtros, descarga, conciliación y el diseño a 375 px.

```powershell
$env:MESA_TEST_DSN = "postgresql://mesa:${encodedPassword}@127.0.0.1:5432/mesa_test"
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked pytest -q
npm run build --prefix frontend
Set-Location frontend
npx playwright install chromium
npm run test:e2e
```

[GitHub Actions](.github/workflows/ci.yml) ejecuta estas comprobaciones en Linux. El historial de Git conserva ramas de trabajo por entregable y etiquetas anotadas para las versiones.
