from __future__ import annotations

import asyncio
import os
from datetime import datetime
from typing import Dict, Optional

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv

from discorbitsonic.common import FAKEBAN_REASON, EIGHT_BALL_RESPONSES, TROLL_PHRASES, choose_one, roll_die
from discorbitsonic.config import config_manager
from discorbitsonic.logging import send_command_log, send_error_report, send_log_message

load_dotenv()

INTENTS = discord.Intents.default()
INTENTS.members = True
INTENTS.message_content = True


class BitsonicBot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(command_prefix="!", intents=INTENTS)
        self.http_session: Optional[aiohttp.ClientSession] = None
        self.is_offline = False
        self.offline_start: Optional[datetime] = None
        self.cooldowns: Dict[str, Dict[int, datetime]] = {}

    async def setup_hook(self) -> None:
        target_guild = config_manager.get("TARGET_GUILD_ID")
        if target_guild:
            guild_obj = discord.Object(id=int(target_guild))
            await self.tree.sync(guild=guild_obj)
        else:
            await self.tree.sync()

        self.http_session = aiohttp.ClientSession()
        self.internet_watch.start()
        await send_log_message(self, "🟢 Bot iniciado", "El bot de Python está en línea.")

    async def close(self) -> None:
        if self.http_session:
            await self.http_session.close()
        await super().close()

    async def on_ready(self) -> None:
        target = config_manager.get("TARGET_GUILD_ID")
        await self.change_presence(activity=discord.Game(name="Bitsonic en Python"))
        if target:
            for guild in list(self.guilds):
                if str(guild.id) != str(target):
                    await guild.leave()
        print(f"Conectado como {self.user}")

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if isinstance(message.channel, discord.DMChannel):
            if config_manager.is_dm_excluded(message.author.id):
                return
            if config_manager.get("DM_MONITORING_ENABLED", True):
                content = message.content or "*Sin texto*"
                description = f"👤 {message.author} ({message.author.id})\n📝 {content}"
                if message.attachments:
                    attachments = "\n".join(f"• {a.filename} ({a.size} bytes)" for a in message.attachments)
                    description += f"\n📎 Adjuntos:\n{attachments}"
                await send_log_message(self, "📬 Mensaje directo", description)
        await self.process_commands(message)

    @tasks.loop(seconds=10)
    async def internet_watch(self) -> None:
        if not self.http_session:
            return
        try:
            async with self.http_session.get("https://www.google.com", timeout=5) as resp:
                online = resp.status == 200
        except Exception:
            online = False

        if not online and not self.is_offline:
            self.is_offline = True
            self.offline_start = datetime.utcnow()
            print("Internet caído")
            return

        if online and self.is_offline:
            end = datetime.utcnow()
            start = self.offline_start or end
            delta = end - start
            msg = (
                "✅ El internet volvió!\n"
                f"⏱ Tiempo caído: {delta}\n"
                f"🕒 Hora de inicio de caída: {start.strftime('%Y-%m-%d %H:%M:%S')} UTC"
            )
            await send_log_message(self, "🌐 Estado de red", msg, discord.Color.green())
            self.is_offline = False
            self.offline_start = None


bot = BitsonicBot()


def ensure_guild(interaction: discord.Interaction) -> bool:
    target = config_manager.get("TARGET_GUILD_ID")
    if target and interaction.guild and str(interaction.guild.id) != str(target):
        return False
    return True


def require_authorized(interaction: discord.Interaction) -> bool:
    return config_manager.is_authorized(interaction.user.id)


@bot.tree.command(description="Muestra la latencia del bot.")
async def ping(interaction: discord.Interaction) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    latency = round(bot.latency * 1000)
    await send_command_log(bot, "ping", interaction.user)
    embed = discord.Embed(title="🏓 Pong!", description=f"Latencia: **{latency}ms**", color=discord.Color.green())
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="8ball", description="Pregunta y recibe la respuesta del 8ball.")
@app_commands.describe(pregunta="La pregunta que quieres hacer")
async def eight_ball(interaction: discord.Interaction, pregunta: str) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    await send_command_log(bot, "8ball", interaction.user)
    respuesta = choose_one(EIGHT_BALL_RESPONSES)
    await interaction.response.send_message(f"🎱 **Pregunta:** {pregunta}\n**Respuesta:** {respuesta}")


@bot.tree.command(description="Lanza un dado")
@app_commands.describe(caras="Número de caras del dado")
async def dado(interaction: discord.Interaction, caras: Optional[int] = 6) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    try:
        resultado = roll_die(caras or 6)
    except ValueError:
        await interaction.response.send_message("❌ El número de caras debe ser al menos 1.", ephemeral=True)
        return
    await send_command_log(bot, "dado", interaction.user, f"Caras: {caras}")
    await interaction.response.send_message(f"🎲 Has lanzado un dado de {caras} caras y salió **{resultado}**")


@bot.tree.command(description="Muestra el avatar de un usuario")
@app_commands.describe(usuario="Usuario objetivo")
async def avatar(interaction: discord.Interaction, usuario: discord.User) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    await send_command_log(bot, "avatar", interaction.user, f"Objetivo: {usuario.id}")
    embed = discord.Embed(title=f"Avatar de {usuario.display_name}", color=discord.Color.blue())
    embed.set_image(url=usuario.display_avatar.url)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(description="Muestra el banner de un usuario")
@app_commands.describe(usuario="Usuario objetivo")
async def banner(interaction: discord.Interaction, usuario: discord.User) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    await send_command_log(bot, "banner", interaction.user, f"Objetivo: {usuario.id}")
    fetched = await bot.fetch_user(usuario.id)
    banner_url = fetched.banner.url if fetched.banner else None
    embed = discord.Embed(title=f"Banner de {fetched.display_name}", color=discord.Color.blue())
    if banner_url:
        embed.set_image(url=banner_url)
        embed.description = "Aquí está el banner del usuario."
    else:
        embed.description = "El usuario no tiene un banner configurado."
    await interaction.response.send_message(embed=embed)


@bot.tree.command(description="Envía un mensaje troll a un usuario")
@app_commands.describe(usuario="Usuario a trolear")
async def trollear(interaction: discord.Interaction, usuario: discord.User) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    cooldown = bot.cooldowns.setdefault("trollear", {})
    now = datetime.utcnow()
    last = cooldown.get(interaction.user.id)
    if last and (now - last).total_seconds() < 3600 and not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("⏳ Espera una hora antes de volver a trolear.", ephemeral=True)
        return
    phrase = choose_one(TROLL_PHRASES).replace("@usuario", usuario.mention)
    cooldown[interaction.user.id] = now
    await send_command_log(bot, "trollear", interaction.user, f"Objetivo: {usuario.id}")
    await interaction.response.send_message(phrase)


@bot.tree.command(description="Simula un ban divertido")
@app_commands.describe(usuario="Usuario a banear")
async def fakeban(interaction: discord.Interaction, usuario: discord.User) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    cooldown = bot.cooldowns.setdefault("fakeban", {})
    now = datetime.utcnow()
    last = cooldown.get(interaction.user.id)
    if last and (now - last).total_seconds() < 3600 and not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message("⏳ Espera antes de volver a usar este comando.", ephemeral=True)
        return
    embed = discord.Embed(title="🚨 Usuario Fake Baneado", description=FAKEBAN_REASON.format(mention=usuario.mention), color=discord.Color.red())
    cooldown[interaction.user.id] = now
    await send_command_log(bot, "fakeban", interaction.user, f"Objetivo: {usuario.id}")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(description="Añade un rol a los miembros que no lo tienen")
@app_commands.describe(rol="Rol a añadir")
@app_commands.checks.has_permissions(manage_roles=True)
async def addrole(interaction: discord.Interaction, rol: discord.Role) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    if not require_authorized(interaction):
        await interaction.response.send_message("❌ No tienes permisos.", ephemeral=True)
        return
    await interaction.response.send_message(f"⏳ Añadiendo rol **{rol.name}**...", ephemeral=True)
    count = 0
    for member in interaction.guild.members:  # type: ignore[union-attr]
        if member.bot:
            continue
        if rol not in member.roles:
            try:
                await member.add_roles(rol, reason=f"Comando ejecutado por {interaction.user}")
                count += 1
            except discord.Forbidden:
                continue
    await send_command_log(bot, "addrole", interaction.user, f"Rol: {rol.name}")
    await interaction.followup.send(f"✅ Rol **{rol.name}** añadido a {count} miembros.", ephemeral=True)


@bot.tree.command(description="Activa o desactiva el modo mantenimiento")
@app_commands.describe(activo="Indica si se activa el modo mantenimiento")
async def maintenance(interaction: discord.Interaction, activo: bool) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    if not require_authorized(interaction):
        await interaction.response.send_message("❌ No tienes permisos.", ephemeral=True)
        return
    config_manager.set("MAINTENANCE_MODE", activo)
    await send_command_log(bot, "maintenance", interaction.user, f"Activo: {activo}")
    await interaction.response.send_message(f"🔧 Modo mantenimiento {'activado' if activo else 'desactivado'}.", ephemeral=True)


@bot.tree.command(description="Envía un mensaje anónimo en el canal actual")
@app_commands.describe(contenido="Mensaje a enviar")
async def msg(interaction: discord.Interaction, contenido: str) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    if not require_authorized(interaction):
        await interaction.response.send_message("❌ No tienes permisos.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    await interaction.channel.send(contenido)  # type: ignore[arg-type]
    await send_command_log(bot, "msg", interaction.user, contenido[:100])
    await interaction.followup.send("✅ Mensaje enviado.", ephemeral=True)


@bot.tree.command(description="Envía un DM a un usuario")
@app_commands.describe(usuario="Destinatario", mensaje="Contenido del mensaje")
async def mdsg(interaction: discord.Interaction, usuario: discord.User, mensaje: str) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    if not require_authorized(interaction):
        await interaction.response.send_message("❌ No tienes permisos.", ephemeral=True)
        return
    try:
        await usuario.send(mensaje)
        await interaction.response.send_message("📩 Mensaje enviado por DM.", ephemeral=True)
        await send_command_log(bot, "mdsg", interaction.user, f"Destino: {usuario.id}")
    except discord.Forbidden:
        await interaction.response.send_message("❌ No se pudo enviar el DM.", ephemeral=True)


@bot.tree.command(description="Recrea el canal actual")
async def nuke(interaction: discord.Interaction) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    if not require_authorized(interaction):
        await interaction.response.send_message("❌ No tienes permisos.", ephemeral=True)
        return
    channel = interaction.channel
    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        await interaction.response.send_message("❌ Solo se puede usar en canales de texto.", ephemeral=True)
        return
    await interaction.response.send_message("💣 Recreando canal...", ephemeral=True)
    new_channel = await channel.clone(reason=f"Nuke solicitado por {interaction.user}")
    await channel.delete(reason="Nuke ejecutado")
    await send_command_log(bot, "nuke", interaction.user, f"Canal: {new_channel.name}")
    await new_channel.send("✨ Canal recreado")


@bot.tree.command(description="Muestra información de ayuda")
async def help(interaction: discord.Interaction) -> None:  # type: ignore[override]
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    await send_command_log(bot, "help", interaction.user)
    description = (
        "Comandos disponibles:\n"
        "• /ping\n"
        "• /8ball\n"
        "• /dado\n"
        "• /avatar\n"
        "• /banner\n"
        "• /trollear\n"
        "• /fakeban\n"
        "• /addrole\n"
        "• /msg\n"
        "• /mdsg\n"
        "• /maintenance\n"
        "• /nuke"
    )
    embed = discord.Embed(title="📋 Comandos", description=description, color=discord.Color.blue())
    embed.set_footer(text="Bitsonic ahora corre en Python 🐍")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(description="Muestra los últimos commits del repositorio")
async def updgit(interaction: discord.Interaction) -> None:
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    commits = []
    if bot.http_session:
        try:
            async with bot.http_session.get(
                "https://api.github.com/repos/TheGaspyGames/Discorbitsonic/commits",
                timeout=10,
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    commits = data[:2]
        except Exception:
            pass
    if not commits:
        await interaction.followup.send("❌ No se pudieron obtener los commits recientes.", ephemeral=True)
        return
    embed = discord.Embed(title="Actualizaciones recientes", color=discord.Color.green())
    for commit in commits:
        embed.add_field(name=commit["commit"]["author"]["date"], value=commit["commit"]["message"], inline=False)
    await send_command_log(bot, "updgit", interaction.user)
    await interaction.followup.send(embed=embed, ephemeral=True)


@bot.tree.command(description="Actualiza la configuración en memoria")
async def update(interaction: discord.Interaction) -> None:  # type: ignore[override]
    if not ensure_guild(interaction):
        await interaction.response.send_message("❌ Este bot solo funciona en el servidor autorizado.", ephemeral=True)
        return
    if not require_authorized(interaction):
        await interaction.response.send_message("❌ No tienes permisos.", ephemeral=True)
        return
    config_manager.reload()
    await send_command_log(bot, "update", interaction.user)
    await interaction.response.send_message("🔄 Configuración recargada desde el archivo.", ephemeral=True)


@bot.tree.error
async def on_tree_error(interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ No tienes permisos para usar este comando.", ephemeral=True)
        return
    await send_error_report(bot, str(error), interaction.command.name if interaction.command else "unknown", interaction.user.id)
    if interaction.response.is_done():
        await interaction.followup.send("❌ Ocurrió un error inesperado.", ephemeral=True)
    else:
        await interaction.response.send_message("❌ Ocurrió un error inesperado.", ephemeral=True)


def main() -> None:
    token = os.environ.get("DISCORD_TOKEN") or os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_TOKEN no está definido")
    bot.run(token)


if __name__ == "__main__":
    main()
