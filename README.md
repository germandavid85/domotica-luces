# Domótica Luces

Herramientas para controlar las luces de un panel inSite / Red IoT Colombia INL8 desde la red local: una app web de un solo archivo, una CLI en Python, un generador de atajos de Siri y utilidades para encontrar el panel y su API.

## IP del panel

El panel está en **`192.168.68.57`** (misma red que la TV en `192.168.68.60`). Todas las herramientas usan esa IP por defecto. Para cambiarla:

- App web: escribe la IP en el formulario de configuración.
- Scripts de Python: usa `--host <IP>` o la variable de entorno `PANEL_HOST`.

## Contenido

| Ruta | Qué es |
| --- | --- |
| `index.html` | App web autocontenida para controlar las zonas |
| `tools/control_lights.py` | CLI: estado, encender, apagar, alternar, apagar todo |
| `tools/discover_panel_endpoints.py` | Descubre endpoints HTTP del panel solo con GET/HEAD/OPTIONS |
| `tools/probe_panel_lan.sh` | (macOS) Busca el panel conectado por cable probando subredes comunes |
| `siri-shortcuts/build_shortcuts.py` | (macOS) Genera atajos de Siri por zona y un menú "Light panel" |
| `docs/panel-api.md` | Resumen de la API local del panel |

## Zonas

1. Sala principal
2. Habitación auxiliar
3. Pasillo
4. Estudio
5. Cocina
6. Comedor
7. Sala
8. Balcón

## App web (`index.html`)

Abre `index.html` directamente en el navegador. En el primer uso la app pide la IP o URL base del panel (por ejemplo `192.168.68.57`) y la normaliza a `http://192.168.68.57`.

La vista de botones grandes usa `switch/{zone}` para alternar sin leer estado. Los botones Encender y Apagar usan endpoints explícitos.

La app dispara los comandos cargando el endpoint en un `iframe` nombrado para evitar depender de CORS. En Android, los controles son enlaces reales al endpoint del panel con `target` hacia ese `iframe`, porque varios navegadores y visores de archivos bloquean peticiones programáticas desde HTML local hacia IPs de red privada.

## CLI (`tools/control_lights.py`)

Requiere Python 3.9 o superior, sin dependencias.

```sh
./tools/control_lights.py status        # nombres y estado de las 8 zonas
./tools/control_lights.py on 6          # enciende el comedor
./tools/control_lights.py off 6
./tools/control_lights.py switch 6
./tools/control_lights.py off-all       # escena "Apagar todo"
./tools/control_lights.py --host 192.168.1.100 status
```

## Atajos de Siri (`siri-shortcuts/build_shortcuts.py`)

Solo en macOS, porque firma los atajos con `shortcuts sign`.

```sh
python3 siri-shortcuts/build_shortcuts.py [--host 192.168.68.57]
```

Crea `siri-shortcuts/unsigned/` (plists sin firmar) y `siri-shortcuts/out/` (archivos `.shortcut` firmados para importar en el iPhone). Ninguna de las dos carpetas se sube al repo. Genera:

- "*Zona* lights on" y "*Zona* lights off" para cada zona.
- "Whole house lights on" (enciende zona por zona, porque el panel no tiene `turn-on-all`) y "Whole house lights off".
- "Light panel": menú de habitación y acción. Se evitan nombres genéricos como "Lights" porque Siri los manda a Apple Home.

## Encontrar el panel

`tools/probe_panel_lan.sh` sirve cuando el panel está conectado por cable a un adaptador USB Ethernet del Mac. Pone IPs fijas temporales en ese adaptador (por defecto el servicio `USB 10/100 LAN`; cámbialo con `PANEL_LAN_SERVICE`), hace ping y prueba puertos en subredes típicas, y al terminar vuelve a DHCP. Puede necesitar `sudo`.

`tools/discover_panel_endpoints.py <IP>` compara cada ruta contra una respuesta 404 de referencia y marca con `*` las que responden distinto. Acepta `--wordlist` con rutas extra y `--json`.

## Endpoints

Ver [docs/panel-api.md](docs/panel-api.md). Los básicos:

```text
GET /api/v2/turn-on/{zone}
GET /api/v2/turn-off/{zone}
GET /api/v2/switch/{zone}
GET /api/v2/turn-off-all
GET /api/v2/status
```
