# SelfPass V3 — Laboratorio local de recuperación de contraseñas

Proyecto Django construido sobre la estructura de SelfPass V2, **únicamente para aprender y validar el flujo de recuperación sin contraseña anterior**. Es un **laboratorio de usuarios ficticios**: no se conecta a QuickPass, Microsoft Entra, Outlook, Microsoft Authenticator ni Active Directory de Estudio de Moda.

## ¿Qué incluye?

- Página inicial que **solo pide el nombre de usuario**, nunca la contraseña actual.
- Código numérico de seis dígitos **simulado**, generado aleatoriamente e **impreso en la terminal** donde corre Django. No se envía ningún correo electrónico.
- Verificación de un solo uso, con **10 minutos** de validez y **máximo cinco intentos**.
- Formulario para establecer y confirmar la nueva contraseña **solo para el usuario ficticio que fue verificado**.
- Límite de solicitudes: máximo 3 por usuario ficticio y 12 por origen cada 15 minutos (control básico de laboratorio).
- Política de contraseñas de EDM (`accounts/validators.py`), visible para el usuario con indicadores en vivo:
  - mínimo 6 caracteres;
  - mayúsculas, minúsculas, números y caracteres especiales (las cuatro clases son obligatorias);
  - sin el nombre de usuario ni partes del nombre completo (partes de 3+ letras, sin distinguir tildes);
  - sin palabras comunes o reconocibles (lista común de Django + lista propia editable `RECOGNIZABLE_WORDS`);
  - no reutilizar ninguna de las últimas 4 contraseñas (se guardan solo sus hashes en `PasswordHistory`);
  - un solo cambio por cuenta cada 24 horas (`PASSWORD_MIN_AGE_HOURS` en `config/settings.py`).
- Centro de ayuda: olvidos, bloqueo temporal, contraseña vencida (atendida por soporte TI) y problemas de verificación.
- Estilos integrados en HTML para evitar errores de archivos estáticos.
- 29 pruebas automatizadas de funcionalidad, política de contraseñas y seguridad de laboratorio.

## Requisitos

- Windows 10 u 11 con Python instalado y compatible con Django 5.2 (3.11–3.13 recomendados para este laboratorio).
- Conexión a Internet solo para instalar Django la primera vez.
- VS Code (opcional).

## Instalación rápida en Windows

1. Extrae el ZIP a una carpeta nueva, por ejemplo `C:\Users\tu_usuario\Downloads\SelfPass-V3`.
2. Abre esa carpeta en VS Code y abre **Terminal > New Terminal**.
3. Verifica que la terminal esté situada en la carpeta que contiene `manage.py`.
4. Ejecuta los comandos (no uses `py`: en algunos equipos no está disponible):

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

También puedes ejecutar `INICIAR.bat` (instala dependencias y prepara la base automáticamente). Para lanzar solo pruebas, ejecuta `PRUEBAS.bat`.

Ahora abre **http://127.0.0.1:8000/**.

## Cómo hacer la demostración

1. En el formulario introduce **`empleado01`** y selecciona **Continuar**. No te pedirá su contraseña actual.
2. Regresa a la **terminal donde está ejecutándose Django**. Encontrarás algo así:

   ```text
   [SELFPASS - LABORATORIO LOCAL]
   Usuario ficticio: empleado01
   Código de prueba: 123456
   Caducidad: 10 minutos | Intentos: 5
   ```

   **El código real será diferente cada vez.**

3. Escribe ese código de seis dígitos en el navegador.
4. Elige una contraseña nueva que cumpla la política (por ejemplo `Lienzo#Azul7`) y confírmala.
5. Verás la pantalla de finalización. Solo se actualiza la contraseña **en la base SQLite local**. No ocurre nada en el AD.
6. Repite el recorrido con `empleado02` o `tienda03`.

> **Importante:** el código impreso en terminal **no es una verificación de identidad apta para empleados reales**. Es un sustituto deliberadamente simulado para probar las pantallas y la lógica sin usar credenciales corporativas.

## Cómo comprobar que no cambia contraseñas ajenas

Ejecuta:

```powershell
.\.venv\Scripts\python.exe manage.py test
```

Hay pruebas que intentan alterar el usuario desde un formulario: el sistema ignora ese dato y modifica solamente el usuario ficticio asociado al código previamente verificado. También se comprueban códigos incorrectos, vencidos, agotamiento de intentos, CSRF, separación entre navegadores y reutilización de códigos.

## Estructura

```text
SelfPass-V3/
├── accounts/
│   ├── management/commands/seed_demo.py
│   ├── migrations/0001_initial.py
│   ├── migrations/0002_recoverychallenge.py
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   └── tests.py
├── config/
│   ├── settings.py
│   └── urls.py
├── templates/
│   ├── base.html
│   ├── partials/styles.html
│   └── accounts/*.html
├── manage.py
├── requirements.txt
├── INICIAR.bat
├── PRUEBAS.bat
├── docs/
│   ├── SIGUIENTE_FASE.md
│   ├── vista_inicio_pc.png
│   └── vista_inicio_movil.png
└── README.md
```

Los archivos `.venv/`, `db.sqlite3` y `.local_secret` se crean en tu computador. No se incluyen en el ZIP.

## Qué significa cada ruta

| URL | Función |
|---|---|
| `/` | Identificación mediante usuario ficticio |
| `/verificar/` | Código temporal de laboratorio |
| `/nueva-contrasena/` | Crear contraseña después de verificar |
| `/listo/` | Pantalla final |
| `/ayuda/` | Orientación según el problema de acceso |

## ¿Qué faltaría para utilizarlo en EDM?

**MUCHO más que cambiar `DEBUG` a `False`. No desplegar este código tal como está.** Antes de utilizarlo con cuentas corporativas habría que:

1. Confirmar el mecanismo de identidad habilitado en Microsoft Entra o definir uno formalmente aprobado por infraestructura y seguridad.
2. Si EDM decide habilitar **Microsoft Entra SSPR**, integrarlo mediante los flujos oficiales de Microsoft. **Esta app no puede activar SSPR ni utilizar Microsoft Authenticator por sí sola.**
3. Si el AD local está sincronizado con Entra, validar **Password Writeback**, licencias y políticas en un grupo piloto.
4. En una alternativa personalizada, definir un servicio de restablecimiento con permisos mínimos, conectividad protegida, auditoría y control de cuentas especiales. No almacenar cuentas privilegiadas en frontend ni enviar contraseñas por HTTP.
5. Separar y asegurar despliegue, configuración, logs, privacidad, rate limiting distribuido, protección contra automatización y registro de auditoría.

El uso corporativo real requiere autorización y pruebas de laboratorio previas. La V3 **no contiene integración con AD ni Entra**.

## Problemas frecuentes

**`py` no se reconoce:** usa `python`, como en los comandos anteriores.

**El puerto 8000 está ocupado:** cierra el servidor anterior con `Ctrl+C` o ejecuta `... manage.py runserver 127.0.0.1:8001` y abre el puerto 8001.

**No aparece el código:** revisa la terminal donde está corriendo `runserver`. Asegúrate de haber ejecutado `seed_demo` y de utilizar `empleado01`, `empleado02` o `tienda03`.

**No carga el diseño:** la hoja de estilo se encuentra en `<style id="selfpass-v3-inline-css">` dentro del HTML. Abre `http://127.0.0.1:8000/` con el servidor nuevo y presiona `Ctrl+Shift+R`. No cargues la carpeta del proyecto como archivo HTML en el navegador.

**Django no encuentra archivos:** verifica que la terminal esté en la carpeta donde está `manage.py`.
