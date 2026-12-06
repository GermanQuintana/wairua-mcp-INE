# Wairua · MCP del INE

Despliegue del [servidor MCP oficial del INE](https://github.com/es-ine/mcp) en un VPS propio.

## Estado

La configuración de este repositorio arranca el MCP con transporte Streamable HTTP y lo publica **solo en `127.0.0.1:8123` del VPS**. No abre un servicio público. Antes de conectar ChatGPT o Claude hay que añadir HTTPS y autenticación individual para los miembros verificados del grupo de Telegram.

Dominio previsto: `ine.cvamarosa.cloud`. No se modifica ninguno de los servicios actuales del dominio.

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

1. Confirmar la identidad SSH del VPS y revisar sus servicios actuales.
2. Crear un bot de Telegram administrador del grupo y un acceso individual que compruebe la membresía.
3. Configurar `ine.cvamarosa.cloud` con HTTPS y el control de acceso.
4. Probar las cinco herramientas MCP desde fuera del VPS y comprobar la revocación al salir del grupo.
5. Redactar las instrucciones de conexión para Claude y ChatGPT web.

El MCP oficial expone herramientas de solo lectura. Las respuestas deben citar al INE y enlazar la tabla de origen. El código upstream se distribuye bajo EUPL-1.2.
