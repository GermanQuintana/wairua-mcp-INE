# Wairua · MCP del INE

Despliegue del [servidor MCP oficial del INE](https://github.com/es-ine/mcp) en un VPS propio.

## Estado

El MCP oficial está instalado y funcionando en el VPS con transporte Streamable HTTP. Se publica **solo en `127.0.0.1:8123` del VPS**. La prueba local negoció el protocolo MCP, descubrió las cinco herramientas y consultó el catálogo público del INE. La puerta OAuth está activa en `ine.cvamarosa.cloud`; rechaza el acceso anónimo y comprueba la pertenencia al grupo VetAI.

**Claude, comprobado de extremo a extremo:** se conectó `INE España` mediante OAuth de Telegram y Claude invocó una herramienta del MCP para responder una consulta sobre el IPC con periodo y enlace a la tabla del INE. El enlace para miembros es `https://ine.cvamarosa.cloud/mcp`; las [instrucciones para el grupo](docs/para-el-grupo.md) explican cómo añadirlo. El plugin privado de ChatGPT está creado para la cuenta del propietario, pero no se ha verificado una consulta desde ChatGPT ni su distribución a los demás miembros.

El DNS y el certificado HTTPS de `ine.cvamarosa.cloud` están configurados. Los servicios existentes siguen intactos.

## Estructura

- `Dockerfile`: descarga una revisión fija del repositorio oficial y prepara el entorno Python.
- `compose.yaml`: ejecuta una instancia del MCP con límites básicos y acceso solo por la interfaz local.
- `.gitignore`: evita publicar credenciales o archivos locales.
- `gateway/`: OAuth para ChatGPT y Claude, inicio de sesión con Telegram y comprobación de membresía del grupo.
- `compose.gateway.yaml`: configuración adicional para la puerta privada; escucha solo en `127.0.0.1:8124` y se conecta a la red del proxy existente.
- `scripts/configure-telegram.sh`: recoge los secretos directamente en la terminal del VPS sin mostrarlos.
- `scripts/renew-ine-cert.sh`: copia al proxy el certificado renovado y recarga Nginx tras validarlo.
- `docs/para-el-grupo.md`: pasos de conexión y limitaciones para los miembros.
- `chatgpt-plugin/`: definición del plugin privado del propietario; su existencia no lo distribuye al grupo.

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

## Comprobaciones pendientes

1. Probar con una segunda cuenta que sea miembro de VetAI y con una que no lo sea.
2. Comprobar en vivo la revocación al salir del grupo. La puerta consulta la membresía en cada solicitud y mantiene una caché de 30 segundos, pero este caso aún no se ha probado con una cuenta real.
3. Probar una consulta desde ChatGPT y resolver cómo ofrecer el acceso a otras cuentas si la plataforma lo permite. El plugin privado del propietario no se comparte automáticamente con el grupo.

El MCP oficial expone herramientas de solo lectura. Las respuestas deben citar al INE y enlazar la tabla de origen. El código upstream se distribuye bajo EUPL-1.2.
