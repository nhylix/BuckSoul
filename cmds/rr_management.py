# pyright: reportInvalidTypeForm=false

import discord
from discord.ext import commands
from addons.rr_helpers import server_check, check_for_role, add_role, remove_role, get_role_members, get_available_roles


class RRManagement(commands.Cog, name="Russian Roulette Management"):
    def __init__(self, bot):
        self.bot = bot
        self.server_cache = set()

    async def cog_check(self, ctx):
        if ctx.guild is None:
            raise commands.NoPrivateMessage()  # Block all commands in DMs
        if ctx.guild.id not in self.server_cache:
            server_check(ctx.guild)
            self.server_cache.add(ctx.guild.id)
        return True

    setup = discord.SlashCommandGroup(
        "role", "Role management commands")  # Main command group
    available_roles = get_available_roles()

    @setup.command(name="assign", description="Assign a role to a user")
    async def assign_role(self, ctx,
                          user: discord.Option(discord.Member, "User to assign role to"),
                          role: discord.Option(str, "Role to assign", choices=available_roles)):
        guild_id = ctx.guild.id

        # Check: Either game admin OR Discord "Manage Server" permission
        if not (check_for_role(guild_id, ctx.author.id, "manager") or ctx.author.guild_permissions.manage_guild):
            raise commands.MissingPermissions(["manage_guild"])

        if check_for_role(guild_id, user.id, role):
            await ctx.respond(f"{user.mention} already has the '{role}' role.", ephemeral=True)
            return

        add_role(guild_id, role, user.id)
        await ctx.respond(f"{user.mention} has been assigned the '{role}' role.")

    @setup.command(name="remove", description="Remove a role from a user")
    async def remove_role_cmd(self, ctx,
                              user: discord.Option(discord.Member, "User to remove role from"),
                              role: discord.Option(str, "Role to remove", choices=available_roles)):
        guild_id = ctx.guild.id

        # Check: Either game admin OR Discord "Manage Server" permission
        if not (check_for_role(guild_id, ctx.author.id, "manager") or ctx.author.guild_permissions.manage_guild):
            raise commands.MissingPermissions(["manage_guild"])

        if not check_for_role(guild_id, user.id, role):
            await ctx.respond(f"{user.mention} doesn't have the '{role}' role.", ephemeral=True)
            return

        remove_role(guild_id, role, user.id)
        await ctx.respond(f"Removed '{role}' from {user.mention}.")

    @setup.command(name="list", description="List all users with a specific role")
    async def list_role(self, ctx,
                        role: discord.Option(str, "Role to list", choices=available_roles)):

        members = get_role_members(ctx.guild.id, role)
        if not members:
            await ctx.respond(f"No users have the '{role}' role.", ephemeral=True)
            return

        # Fetch member objects to get display names
        member_names = []
        for uid in members:
            member = ctx.guild.get_member(uid)
            if member:  # Member might have left the server
                member_names.append(member.display_name)
            else:
                member_names.append(f"Unknown User ({uid})")

        await ctx.respond(f"**{role.capitalize()} role:**\n" + "\n".join(member_names))

    @commands.Cog.listener()
    async def on_application_command_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.respond("❌ You need 'Manage Server' permission or the 'manager' role to use this command!", ephemeral=True)
        elif isinstance(error, commands.CheckFailure):
            await ctx.respond(f"❌ {str(error)}", ephemeral=True)
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.respond(f"❌ Missing argument: {error.param.name}", ephemeral=True)
        elif isinstance(error, commands.BadArgument):
            await ctx.respond("❌ Invalid argument type.", ephemeral=True)
        else:
            await ctx.respond("❌ An unexpected error occurred. Please try again later.", ephemeral=True)
            print(f"Error in role command {ctx.command}: {error}")


def setup(bot):
    bot.add_cog(RRManagement(bot))
