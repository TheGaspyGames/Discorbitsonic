Discorbitsonic ahora funciona con un stack 100% Python usando [discord.py](https://discordpy.readthedocs.io/). El bot sigue
ofreciendo utilidades de moderación, monitoreo básico y comandos divertidos en un formato sencillo de desplegar.

## Características principales
- **Comandos slash de utilidad**: ping, 8ball, dado, avatar, banner, mensajes anónimos y más.
- **Herramientas de administración**: añadir roles, recrear canales, enviar DMs y activar modo mantenimiento.
- **Logs básicos**: registra uso de comandos y mensajes directos en el canal configurado.
- **Monitor de red**: notifica cuando el bot pierde y recupera conexión a internet.

## Requisitos
- Python 3.10+
- Un bot de Discord y su token (`DISCORD_TOKEN` o `BOT_TOKEN`)

## Instalación
1. Clona este repositorio:
   ```sh
   git clone https://github.com/tuusuario/Discorbitsonic.git
   cd Discorbitsonic
   ```
2. Crea un entorno virtual e instala dependencias:
   ```sh
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Crea un archivo `.env` en la raíz con tu token:
   ```env
   DISCORD_TOKEN=tu_token_de_discord
   ```
4. Ajusta `config.json` con los IDs de tu servidor y canal de logs.
5. Inicia el bot:
   ```sh
   python bot.py
   ```

## Estructura del proyecto
- `bot.py`: Punto de entrada principal con los comandos y eventos.
- `discorbitsonic/`: Utilidades compartidas (configuración, logs, helpers).
- `config.json`: Configuración del servidor objetivo, canal de logs y opciones opcionales.

## Comandos principales
- **Utilidad**: `/ping`, `/8ball`, `/dado`, `/avatar`, `/banner`, `/trollear`, `/fakeban`, `/help`.
- **Administración**: `/addrole`, `/msg`, `/mdsg`, `/maintenance`, `/nuke`, `/update`, `/updgit`.

## Monitor de red
El bot revisa la conectividad cada pocos segundos y envía un log cuando se pierde y recupera conexión.

## Contribuir
Las contribuciones son bienvenidas. Abre un issue o pull request con ideas o mejoras.

## Licencia
MIT
