# SelfPass: siguiente fase — integración corporativa

Esta V3 es **una demostración local que no envía correos ni realiza ninguna llamada a Active Directory**. Al terminar el recorrido, se actualiza únicamente el hash de contraseña de un usuario ficticio dentro de SQLite.

## Decisiones acordadas

- Recuperación posible sin conocer la contraseña anterior.
- La mayoría de los empleados utiliza Microsoft Authenticator para Microsoft 365.
- La prueba actual en el portal de Microsoft informó que SSPR no está habilitado para el empleado probado.
- EDM permite que la cuenta se desbloquee como resultado del restablecimiento de contraseña.
- Las contraseñas vencidas se escalan a soporte TI por el procedimiento vigente.
- No se incorpora un botón independiente para desbloquear cuentas.

## La opción más sencilla para una fase empresarial

**Proponer un piloto de Microsoft Entra SSPR para cuentas de prueba.** Evaluar con el administrador:

1. Si las cuentas de Windows pertenecen al AD local y están sincronizadas con Microsoft Entra.
2. Si existen licencias suficientes para SSPR con escenarios híbridos y Password Writeback.
3. Si los métodos de autenticación registrados sirven para recuperación y cumplen la política de la organización.
4. Si puede habilitarse SSPR **solo para un grupo piloto** y una cuenta de prueba sincronizada.
5. Si al restablecer se actualiza el AD local y la cuenta puede iniciar sesión nuevamente, incluyendo el comportamiento de bloqueo.
6. Qué ocurre con cuentas especiales, cuentas de servicio y contraseñas vencidas.

**Importante:** un portal Django propio no puede activar Microsoft Authenticator o SSPR mediante un simple cambio de URL. Sin aprobación y habilitación de los servicios, no existe una conexión corporativa segura y funcional.

## Decisión de arquitectura

Si infraestructura habilita SSPR, la app SelfPass puede mantenerse como portal de ayuda y **redirigir al flujo oficial de Microsoft**, dejando a Entra la verificación, captura de contraseña y restablecimiento. Esto es preferible a pedir claves o códigos de Microsoft dentro del HTML de SelfPass.

Si se exige que toda la experiencia ocurra dentro de un portal personalizado, será necesario un análisis de identidad, APIs compatibles y permisos por parte del equipo responsable, no reutilizar el código local de consola ni crear una falsa pantalla de Authenticator.

## Condiciones antes de producción

- HTTPS obligatorio en cada componente que gestione identidad o contraseñas.
- Servicio de identidad aprobado; no verificar identidad mediante el mismo buzón corporativo como único factor.
- Revisión de seguridad, monitoreo, auditoría, límites de intentos distribuidos, tratamiento de datos y restricciones por OU/grupo.
- Nunca incluir cuentas privilegiadas de AD, secretos ni claves de Microsoft en el frontend o en un repositorio.
- Probar con cuentas y servidores de laboratorio antes de tocar usuarios reales.

## Guion breve para presentar el prototipo

> SelfPass es una propuesta de autoservicio de recuperación de contraseñas. La fase actual demuestra cómo el empleado puede recuperar una cuenta sin conocer su contraseña anterior, con verificación, expiración, límite de intentos y restricción por usuario. Por ahora el proceso se ejecuta completamente con usuarios ficticios. La siguiente etapa sería validar Microsoft Entra SSPR y Password Writeback con infraestructura en un grupo piloto, para integrar un servicio empresarial seguro.
