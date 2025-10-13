import discord, asyncio # pip install py-cord asyncio
from discord.ext import commands # Pre-installed with py-cord
from cmds.roulette import database # Local file

class RoleSetup(commands.Cog):
    def __init__(self, bot):
        self.bot = bot 
        
    config = discord.SlashCommandGroup("config", "Configuration commands")

    @config.command(name="setup", description="Configure role IDs for the roulette system.")
    @commands.has_permissions(administrator=True)
    async def config_roles(self, ctx):
        await ctx.response.defer(ephemeral=True) # Acknowledge command
        role_ids = {}
        role_prompts = [
            ("malevolent", "Please provide the Malevolent Role ID."),
            ("benevolent", "Please provide the Benevolent Role ID."),
            ("purple", "Please provide the Purple Role ID."),
            ("crazy", "Please provide the Crazy Role ID."),
            ("tien", "Please provide the Tien Role ID."),
            ("dead", "Please provide the Dead Role ID."),
            ("admin", "Please provide the Admin Role ID."),
        ]

        for key, prompt in role_prompts: # Loop through each role prompt
            await ctx.followup.send(prompt, ephemeral=True)

            def check(message):
                return (
                    message.author == ctx.author # Ensure it's the command invoker
                    and message.channel == ctx.channel # Same channel
                )

            try:
                message = await self.bot.wait_for("message", check=check, timeout=60) # 60 second timeout
                if message.content.lower() in ("cancel", "stop"): 
                    await ctx.followup.send("❌ Command canceled.", ephemeral=True)
                    return
                if isinstance(message.content, str) and not message.content.isdigit(): # If the command isn't cancelled, ensure it's numeric
                    await ctx.followup.send("❌ Please provide a valid numeric role ID. Command canceled.", ephemeral=True)
                    return
                role_id = int(message.content)
                role = ctx.guild.get_role(role_id)
                if role is None: # Invalid role ID, role not found on the guild
                    await ctx.followup.send(f"❌ Invalid role ID: {role_id}. Please try again.", ephemeral=True)
                    return
                role_ids[key] = role_id
                await message.delete() # Clean up user message
            except asyncio.TimeoutError: # If the user takes too long
                await ctx.followup.send("❌ You took too long to respond. Command canceled.", ephemeral=True)
                return

        database.update_one({"_id": "roles"}, {"$set": role_ids}, upsert=True) # Save to DB
        await ctx.followup.send(
            embed=discord.Embed(
                title="✅ Roles Updated",
                description="All role IDs were saved successfully!",
                color=discord.Color.green(),
            ),
            ephemeral=True,
        )

def setup(bot):
    bot.add_cog(RoleSetup(bot))