# Wairua · MCP del INE

Despliegue del [servidor MCP oficial del INE](https://github.com/es-ine/mcp) en un VPS propio.

## Estado

El MCP oficial está instalado y funcionando en el VPS con transporte Streamable HTTP. Se publica **solo en `127.0.0.1:8123` del VPS**. No hay un servicio público todavía. La prueba local negoció el protocolo MCP, descubrió las cinco herramientas y consultó el catálogo público del INE. Antes de conectar ChatGPT o Claude hay que añadir HTTPS y autenticación individual para los miembros verificados del grupo de Telegram.

El DNS de `ine.cvamarosa.cloud` ya apunta al VPS. Aún no se ha configurado HTTPS ni se ha abierto el MCP en ese dominio. Los servicios existentes siguen intactos.

## Estructura

- `Dockerfile`: descarga una revisión fija del repositorio oficial y prepara el entorno Python.
- `compose.yaml`: ejecuta una instancia del MCP con límites básicos y acceso solo por la interfaz local.
- `.gitignore`: evita publicar credenciales o archivos locales.

## Puesta en marcha privada

En un VPS con Docker Compose, desde la raíz de este repositorio:

```sh
docker compose build
docker compose up -d
docker compose ps
```

La ruta MCP prevista es `http://127.0.0.1:8123/mcp`. Esta dirección solo sirve dentro del VPS. No se debe cambiar el enlace de `127.0.0.1` por `0.0.0.0` ni publicar el puerto 8123 directamente.

## Pendiente antes de compartir

1. Confirmar que `@vetAI_bot` es administrador del grupo y registrar la URL de acceso en BotFather.
2. Añadir autorización individual con Telegram y comprobación de membresía.
3. Configurar `ine.cvamarosa.cloud` con HTTPS en el proxy existente.
4. Probar las cinco herramientas MCP desde fuera del VPS y comprobar la revocación al salir del grupo.
5. Redactar las instrucciones de conexión para Claude y ChatGPT web.

El MCP oficial expone herramientas de solo lectura. Las respuestas deben citar al INE y enlazar la tabla de origen. El código upstream se distribuye bajo EUPL-1.2.
