
import discord
from discord.ext import commands

from core import checks
from core.models import PermissionLevel


class Priority(commands.Cog):
    """Priority - ModMail ticket priority management."""

    def __init__(self, bot):
        self.bot = bot
        self.coll = bot.api.get_plugin_partition(self)

    PRIORITIES = {
        "low": {
            "emoji": "🟢",
            "color": discord.Color.green(),
        },
        "normal": {
            "emoji": "⚪",
            "color": discord.Color.light_grey(),
        },
        "high": {
            "emoji": "🟠",
            "color": discord.Color.orange(),
        },
        "urgent": {
            "emoji": "🔴",
            "color": discord.Color.red(),
        },
    }

    @commands.command(name="priority")
    @checks.thread_only()
    @checks.has_permissions(PermissionLevel.MODERATOR)
    async def priority(self, ctx, level: str = None):
        """Set or view the current ticket priority."""

        thread = ctx.thread
        channel = thread.channel

        # Retrieve saved priority
        data = await self.coll.find_one({
            "channel_id": str(channel.id)
        })

        current = data.get("priority", "normal") if data else "normal"

        # View current priority
        if level is None or level.lower() == "view":
            info = self.PRIORITIES[current]

            embed = discord.Embed(
                title="Ticket Priority",
                description=(
                    f"{info['emoji']} Current priority: "
                    f"**{current.capitalize()}**"
                ),
                color=info["color"],
            )

            return await ctx.send(embed=embed)

        level = level.lower()

        # Validate priority
        if level not in self.PRIORITIES:
            return await ctx.send(
                "Invalid priority. Choose: `low`, `normal`, "
                "`high`, or `urgent`."
            )

        info = self.PRIORITIES[level]

        # Remove an existing priority prefix
        name = channel.name

        for priority in self.PRIORITIES.values():
            prefix = priority["emoji"] + "-"
            if name.startswith(prefix):
                name = name[len(prefix):]
                break

        # Add new priority prefix
        new_name = f"{info['emoji']}-{name}"[:100]

        try:
            await channel.edit(
                name=new_name,
                reason=f"Ticket priority changed to {level}"
            )
        except discord.Forbidden:
            return await ctx.send(
                "I don't have permission to rename this channel."
            )

        # Save priority
        await self.coll.update_one(
            {"channel_id": str(channel.id)},
            {
                "$set": {
                    "channel_id": str(channel.id),
                    "priority": level,
                    "updated_by": str(ctx.author.id),
                }
            },
            upsert=True,
        )

        # Send priority notification
        embed = discord.Embed(
            title="Ticket Priority Updated",
            description=(
                f"Priority changed to "
                f"{info['emoji']} **{level.capitalize()}**"
            ),
            color=info["color"],
        )

        embed.add_field(
            name="Updated by",
            value=ctx.author.mention,
            inline=True,
        )

        embed.add_field(
            name="Ticket",
            value=channel.mention,
            inline=True,
        )

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Priority(bot))
