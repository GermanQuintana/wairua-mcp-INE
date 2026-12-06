# Cómo consultar el INE desde Claude

El grupo VetAI puede conectar el servidor MCP `INE España` a Claude. La conexión del propietario ya se probó con una consulta real a la API del INE. Cada miembro debe autorizarla con **la misma cuenta de Telegram que pertenece al grupo**.

1. Abre Claude en el navegador e inicia sesión.
2. En **Plugins** o **Conectores**, elige **Añadir conector personalizado**. Si aparece el menú **Personalizar → Conectores → Añadir → Personalizado**, es la misma función.
3. Pega esta dirección: `https://ine.cvamarosa.cloud/mcp`.
4. Añade el conector `INE España` y pulsa **Conectar**. Si Claude pregunta por el tipo de registro, usa el registro automático (DCR).
5. Pulsa **Seguir con Telegram**. En Telegram, comprueba que la solicitud muestra `ine.cvamarosa.cloud` y aprueba **Iniciar sesión** con tu cuenta del grupo.
6. Vuelve a Claude y pregunta, por ejemplo: «Usa INE España para buscar la última cifra de población de mi municipio. Indica el año y enlaza la tabla del INE».

No hace falta instalar nada en el móvil ni compartir contraseñas, tokens o claves del bot. Si Telegram muestra una solicitud que no reconoces, recházala. Si no aparece la conexión en Claude, vuelve al navegador donde empezaste y comprueba que usaste la cuenta de Telegram miembro del grupo.

La conexión a ChatGPT para los demás miembros **todavía no se ha probado ni distribuido**. El propietario tiene un plugin privado en su cuenta; eso no da acceso automático a otras cuentas. Las opciones de conectores personalizados y su disponibilidad en móvil dependen del plan y la interfaz de cada servicio. Configura primero el conector desde el navegador.

El servidor usa datos públicos del INE y herramientas de consulta. Al compartir una respuesta, incluye el periodo de los datos y el enlace a la tabla de origen. El servicio funciona en un VPS privado y puede interrumpirse por mantenimiento o límites del servidor o del INE.
