# API local del panel INL8

Resumen de la API HTTP local del panel inSite / Red IoT Colombia INL8 (firmware 3.1.1), tomado de la especificación Swagger del fabricante y de pruebas en la red de la casa. No se vio autenticación en los endpoints de luces. Todas las rutas son relativas a `http://<IP_DEL_PANEL>` (por defecto `192.168.68.57`).

## Luces (las que usan las herramientas de este repo)

| Método | Ruta | Qué hace |
| --- | --- | --- |
| GET | `/api/v2/turn-on/{zone}` | Enciende la zona 1 a 8 |
| GET | `/api/v2/turn-off/{zone}` | Apaga la zona |
| GET | `/api/v2/switch/{zone}` | Alterna la zona |
| GET | `/api/v2/turn-off-all` | Escena "Apagar todo" |
| GET | `/api/v2/status` | Estado de zonas (`zones.z1` ... `z8`) |
| GET | `/api/v2/status/relays` | Estado de relés (`relays.r1` ... `r8`) |
| GET | `/info` | Nombre del equipo, firmware y nombres de zonas (`data.graphics.lights.l1` ...) |

No existe `/api/v2/turn-on-all` (responde 404). Para encender todo hay que encender cada zona.

## Otras escenas

| Método | Ruta | Qué hace |
| --- | --- | --- |
| GET | `/api/v2/turn-off-all/exclude/{zone}` / `include/{zone}` | Excluir o incluir zona en "Apagar todo" |
| GET | `/api/v2/simulator` | Alterna el simulador de presencia |
| GET | `/api/v2/energy-saving` | Alterna el modo ahorro de energía |
| GET | `/api/v2/scene/excluded-zones` | Zonas excluidas de las escenas |

## Información y red

| Método | Ruta | Qué hace |
| --- | --- | --- |
| GET | `/api-version`, `/api/v2/version`, `/api/v2/time` | Versión de API, firmware y hora |
| GET | `/api/v2/network`, `/api/v2/network/ip/{if}` | Interfaces e IP |
| GET | `/network/scan` | Redes Wi-Fi cercanas |

## Con cuidado

Estas rutas cambian configuración y no las usan las herramientas del repo: `POST /network/set-wifi`, `POST /api/v2/network/ip/{if}`, `/api/v2/room`, `/api/v2/custom-device`, `/api/v2/pic/*` (incluye `reboot` y `factory-reset`, ¡aunque son GET!) y `/api/v2/alarm/*` (arma y desarma la alarma con PIN). `tools/discover_panel_endpoints.py` solo usa GET, HEAD y OPTIONS con rutas que no cambian estado por defecto.

También hay cortinas: `/api/v2/move-up/{id}`, `/api/v2/move-down/{id}`, `/api/v2/stop/{id}`.
