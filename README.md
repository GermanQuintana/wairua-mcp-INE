# Wairua · MCP del INE

Despliegue del [servidor MCP oficial del INE](https://github.com/es-ine/mcp) en un VPS propio.

## Estado

El MCP oficial está instalado y funcionando en el VPS con transporte Streamable HTTP. Se publica **solo en `127.0.0.1:8123` del VPS**. La prueba local negoció el protocolo MCP, descubrió las cinco herramientas y consultó el catálogo público del INE. La puerta OAuth está activa en `ine.cvamarosa.cloud`; rechaza el acceso anónimo. Falta completar y probar el inicio de sesión desde ChatGPT y Claude antes de compartir el enlace.

El DNS y el certificado HTTPS de `ine.cvamarosa.cloud` están configurados. Los servicios existentes siguen intactos.

## Estructura

- `Dockerfile`: descarga una revisión fija del repositorio oficial y prepara el entorno Python.
- `compose.yaml`: ejecuta una instancia del MCP con límites básicos y acceso solo por la interfaz local.
- `.gitignore`: evita publicar credenciales o archivos locales.
- `gateway/`: OAuth para ChatGPT y Claude, inicio de sesión con Telegram y comprobación de membresía del grupo.
- `compose.gateway.yaml`: configuración adicional para la puerta privada; escucha solo en `127.0.0.1:8124` y se conecta a la red del proxy existente.
- `scripts/configure-telegram.sh`: recoge los secretos directamente en la terminal del VPS sin mostrarlos.
- `scripts/renew-ine-cert.sh`: copia al proxy el certificado renovado y recarga Nginx tras validarlo.

## Puesta en marcha privada

En un VPS con Docker Compose, desde la raíz de este repositorio:

```sh
docker compose build
docker compose up -d
docker compose ps
```

La ruta MCP prevista es `http://127.0.0.1:8123/mcp`. Esta dirección solo sirve dentro del VPS. No se debe cambiar el enlace de `127.0.0.1` por `0.0.0.0` ni publicar el puerto 8123 directamente.

## Puerta de acceso

El propietario crea un bot exclusivo, activa OpenID Connect en BotFather y registra `https://ine.cvamarosa.cloud/auth/telegram/callback` como Redirect URI y `https://ine.cvamarosa.cloud` como Trusted Origin. El bot debe ser administrador del grupo para que Telegram confirme de forma fiable la membresía. En la terminal del VPS, `bash scripts/configure-telegram.sh` solicita Client ID, Client Secret y token del bot sin eco, y guarda los secretos fuera de Git. `python3 scripts/list_groups.py` muestra los grupos vistos por el bot, sin imprimir el token. Después se añade `TELEGRAM_GROUP_ID=<id>` al archivo privado `.env`.

La configuración adicional se inicia con `docker compose -f compose.yaml -f compose.gateway.yaml up -d --build`. En el VPS escucha solo en localhost; el proxy HTTPS se conecta por una red Docker privada y publica **solo** la puerta OAuth, nunca el contenedor MCP interno.

## Pendiente antes de compartir

1. Confirmar las direcciones de retorno y origen permitido en BotFather.
2. Probar el inicio de sesión y las cinco herramientas MCP desde ChatGPT o Claude.
3. Comprobar la revocación al salir del grupo.
4. Redactar las instrucciones de conexión para Claude y ChatGPT web.

El MCP oficial expone herramientas de solo lectura. Las respuestas deben citar al INE y enlazar la tabla de origen. El código upstream se distribuye bajo EUPL-1.2.
