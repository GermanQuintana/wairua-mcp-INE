# Cómo consultar el INE desde Claude

El grupo VetAI puede conectar el servidor MCP `INE España` a Claude. La conexión del propietario ya se probó con una consulta real a la API del INE. Cada miembro debe autorizarla con **la misma cuenta de Telegram que pertenece al grupo**.

1. Abre Claude en el navegador e inicia sesión.
2. En **Plugins** o **Conectores**, elige **Añadir conector personalizado**. Si aparece el menú **Personalizar → Conectores → Añadir → Personalizado**, es la misma función.
3. Pega esta dirección: `https://ine.cvamarosa.cloud/mcp`.
4. Añade el conector `INE España` y pulsa **Conectar**. Si Claude pregunta por el tipo de registro, usa el registro automático (DCR).
5. Pulsa **Seguir con Telegram**. En Telegram, comprueba que la solicitud muestra `ine.cvamarosa.cloud` y aprueba **Iniciar sesión** con tu cuenta del grupo.
6. Vuelve a Claude y pregunta, por ejemplo: «Usa INE España para buscar la última cifra de población de mi municipio. Indica el año y enlaza la tabla del INE».

No hace falta instalar nada en el móvil ni compartir contraseñas, tokens o claves del bot. Si Telegram muestra una solicitud que no reconoces, recházala. Si no aparece la conexión en Claude, vuelve al navegador donde empezaste y comprueba que usaste la cuenta de Telegram miembro del grupo.

ChatGPT web ya se probó con la cuenta del propietario: el acceso con Telegram y una consulta al INE funcionaron. El complemento `INE VetAI` de esa cuenta es privado y **todavía no está distribuido al grupo**. Quien tenga la opción **Añadir servidor MCP personalizado** en ChatGPT web puede probar a crear uno con la misma dirección `https://ine.cvamarosa.cloud/mcp`, elegir OAuth y autorizarse con su cuenta de Telegram del grupo. La conexión desde una segunda cuenta y el uso en la aplicación móvil de ChatGPT siguen pendientes de comprobación.

El servidor usa datos públicos del INE y herramientas de consulta. Al compartir una respuesta, incluye el periodo de los datos y el enlace a la tabla de origen. El servicio funciona en un VPS privado y puede interrumpirse por mantenimiento o límites del servidor o del INE.
