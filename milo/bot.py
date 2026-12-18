import logging

import discord
from discord import app_commands

from .brain import Brain, Incoming

log = logging.getLogger("milo.bot")

IMAGE_TYPES = ("image/png", "image/jpeg", "image/webp", "image/gif")


class MiloBot(discord.Client):
    def __init__(self, brain: Brain):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.brain = brain
        self.tree = app_commands.CommandTree(self)
        self._register_commands()

    def _register_commands(self) -> None:
        @self.tree.command(name="forget", description="Delete everything Milo remembers about you")
        async def forget(interaction: discord.Interaction):
            n = await self.brain.memory.forget(interaction.user.id)
            await interaction.response.send_message(f"Done. I forgot {n} things about you.", ephemeral=True)

        @self.tree.command(name="memory", description="How much does Milo remember about you?")
        async def memory(interaction: discord.Interaction):
            n = await self.brain.memory.count(interaction.user.id)
            await interaction.response.send_message(f"I remember {n} things you've told me. /forget wipes them.", ephemeral=True)

    async def setup_hook(self) -> None:
        await self.tree.sync()

    async def on_ready(self) -> None:
        log.info("logged in as %s", self.user)

    def _addressed(self, message: discord.Message) -> bool:
        if isinstance(message.channel, discord.DMChannel):
            return True
        if self.user in message.mentions:
            return True
        ref = message.reference
        return bool(ref and isinstance(ref.resolved, discord.Message) and ref.resolved.author == self.user)

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        text = message.clean_content.replace(f"@{self.user.display_name}", "").strip() if self.user else message.content
        if not self._addressed(message):
            # still follow the conversation, so a later ping has context
            self.brain.context.add(message.channel.id, message.author.display_name, text)
            return
        image = next((a.url for a in message.attachments if (a.content_type or "").split(";")[0] in IMAGE_TYPES), None)
        async with message.channel.typing():
            reply = await self.brain.reply(
                Incoming(message.author.id, message.author.display_name, message.channel.id, text or "(image)", image)
            )
        await message.reply(reply.text[:2000], mention_author=False)
