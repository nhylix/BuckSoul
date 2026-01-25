# pyright: reportInvalidTypeForm=false

import discord
from discord.ext import commands
import time
import random
import asyncio
import yaml
from addons.rr_helpers import server_check, check_for_role, add_role, remove_role, clear_role


class Roulette(commands.Cog, name="Russian Roulette"):
    def __init__(self, bot):
        self.bot = bot
        self.server_cache = set()
        self.cooldowns = {}  # {user_id: {command_name: timestamp}}; Resets on bot restart

        with open("config.yaml") as f:
            config = yaml.safe_load(f)
            self.cooldown_times = config["cooldowns"]
            self.dead_gifs = config["gifs"]["kill"]
            self.alive_gifs = config["gifs"]["miss"]

    game = discord.SlashCommandGroup(
        "roulette", "Roulette commands")  # Main command group

    async def cog_check(self, ctx):
        if ctx.guild is None:
            raise commands.NoPrivateMessage()  # Block all commands in DMs
        if ctx.guild.id not in self.server_cache:
            server_check(ctx.guild)
            self.server_cache.add(ctx.guild.id)
        return True

    async def cooldown(self, ctx, user: discord.Member, cmd: str, action: str):
        if action.lower() == "set":
            if user.id not in self.cooldowns:  # Add this check
                self.cooldowns[user.id] = {}
            self.cooldowns[user.id][cmd] = time.time(
            ) + self.cooldown_times.get(cmd, 0)

        elif action.lower() == "remove":
            self.cooldowns[user.id].pop(cmd, None)

        elif action.lower() == "clear":
            self.cooldowns.pop(user.id, None)

        elif action.lower() == "check":
            if user.id not in self.cooldowns:
                self.cooldowns[user.id] = {}
            if cmd in self.cooldowns[user.id]:
                if time.time() < self.cooldowns[user.id][cmd]:
                    return True
            return False

    def dead_check(ctx):
        if check_for_role(ctx.guild.id, ctx.author.id, "dead"):
            raise commands.CheckFailure(
                "You are already dead, silly. You can't run this command.")
        return True

    @game.command(name="shoot", description="Shoot someone!")
    @commands.check(dead_check)
    async def shoot(self, ctx, user: discord.User):  # Target user
        # If not on cooldown
        if not await self.cooldown(ctx, ctx.author, "shoot", "check"):
            await ctx.respond(f"{ctx.author.mention} loads a bullet, targeting {user.mention}!")
            await self.cooldown(ctx, ctx.author, "shoot", "set")

            chambers = [0] * 4 + [1]
            random.shuffle(chambers)  # 1 in 5 chance to die

            await asyncio.sleep(2)

            if chambers[0] == 1:  # Live bullet
                embed = discord.Embed(
                    title="BANG!", description=f"{user.mention} bit the dust!", color=discord.Color.red())
                embed.set_image(url=random.choice(self.dead_gifs))
                await ctx.send(embed=embed)
                add_role(ctx.guild.id, "dead", user.id)

            else:  # Empty chamber
                embed = discord.Embed(
                    title="Click!", description=f"{user.mention} survived!", color=discord.Color.green())
                embed.set_image(url=random.choice(self.alive_gifs))
                await ctx.send(embed=embed)
        else:  # On cooldown
            round_time = round(
                self.cooldowns[ctx.author.id]["shoot"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="bigshot", description="Charge up and shoot two users at once! (Malevolent Sheriff)")
    @commands.check(dead_check)
    async def bigshot(self, ctx, user1: discord.User, user2: discord.User):  # Target two users
        # If not on cooldown
        if not await self.cooldown(ctx, ctx.author, "bigshot", "check"):
            if not check_for_role(ctx.guild.id, ctx.author.id, "malevolent"):
                return await ctx.respond("You need to be the Malevolent Sheriff to use this command!", ephemeral=True)
            if user1.id == user2.id:
                # Prevent shooting the same user
                return await ctx.respond("You can't shoot the same person twice!", ephemeral=True)

            await ctx.respond(f"{ctx.author.mention} loads up, aiming at {user1.mention} and {user2.mention}!")
            await self.cooldown(ctx, ctx.author, "bigshot", "set")

            chambers = [0] * 2 + [1]
            random.shuffle(chambers)  # 1 in 3 chance to die

            await asyncio.sleep(2)

            if chambers[0] == 1:  # Live bullets
                embed = discord.Embed(
                    title="BANG!", description=f"{user1.mention} and {user2.mention} disappeared!", color=discord.Color.red())
                embed.set_image(url=random.choice(self.dead_gifs))
                await ctx.send(embed=embed)
                add_role(ctx.guild.id, "dead", user1.id)
                add_role(ctx.guild.id, "dead", user2.id)

            else:  # Empty chambers
                embed = discord.Embed(
                    title="Click!", description=f"{user1.mention} and {user2.mention} survived!", color=discord.Color.green())
                embed.set_image(url=random.choice(self.alive_gifs))
                await ctx.send(embed=embed)

        else:  # On cooldown
            round_time = round(
                self.cooldowns[ctx.author.id]["bigshot"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="gambit", description="Select 5 people and spin the chamber! (Crazy Sheriff)")
    @commands.check(dead_check)
    async def gambit(self, ctx, user1: discord.Member, user2: discord.Member, user3: discord.Member, user4: discord.Member, user5: discord.Member):  # Target five users
        # If not on cooldown
        if not await self.cooldown(ctx, ctx.author, "gambit", "check"):
            if not check_for_role(ctx.guild.id, ctx.author.id, "crazy"):
                return await ctx.respond("You need to be the Crazy Sheriff to use this command!", ephemeral=True)

            # Include the command user in the selection
            users = [user1, user2, user3, user4, user5, ctx.author]
            if len(users) != len(set(users)):  # Check for duplicates
                return await ctx.respond("You can't select the same person twice!", ephemeral=True)

            # Set cooldown
            await self.cooldown(ctx, ctx.author, "gambit", "set")
            await ctx.respond(f"{ctx.author.mention} spins the chamber...!")
            await asyncio.sleep(2)

            bullet = random.choice(users)  # Randomly select one user to die
            embed = discord.Embed(
                title="BANG!", description=f"{bullet.mention} was disintegrated!", color=discord.Color.red())
            embed.set_image(url=random.choice(self.dead_gifs))
            await ctx.send(bullet.mention, embed=embed)
            add_role(ctx.guild.id, "dead", bullet.id)
        else:  # On cooldown
            round_time = round(
                self.cooldowns[ctx.author.id]["gambit"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="chiaoutzu", description="Suicide, but you take someone's life with yourself! (Tien Sheriff)")
    async def boom(self, ctx, user1: discord.Member, user2: discord.Member):  # Target two users
        if not check_for_role(ctx.guild.id, ctx.author.id, "tien"):
            # Check for Tien role
            return await ctx.respond("You need to be the Tien Sheriff to use this command!", ephemeral=True)
        if user1.id == user2.id:
            # Check for same user
            return await ctx.respond("You can't select the same person twice! They are gonna die anyway", ephemeral=True)

        add_role(ctx.guild.id, "dead", user1.id)
        add_role(ctx.guild.id, "dead", ctx.author.id)

        embed = discord.Embed(
            title="BANG!", description=f"{ctx.author.mention} killed themselves, taking {user1.mention} with them!", color=discord.Color.red())
        embed.set_image(url=random.choice(self.dead_gifs))
        await ctx.respond(user1.mention, embed=embed)

        await ctx.send(f"And...")

        if random.choice([0, 1]) == 0:  # 50% chance for second user to die
            embed = discord.Embed(
                title="BANG!", description=f"{user2.mention} was disintegrated!", color=discord.Color.red())
            embed.set_image(url=random.choice(self.dead_gifs))
            await ctx.send(user2.mention, embed=embed)
            add_role(ctx.guild.id, "dead", user2.id)
        else:
            embed = discord.Embed(
                title="Click!", description=f"{user2.mention} survived!", color=discord.Color.green())
            embed.set_image(url=random.choice(self.alive_gifs))
            await ctx.send(user2.mention, embed=embed)

    @game.command(name="save", description="Revive someone! (Benevolent Sheriff, can't revive yourself or while dead)")
    async def save(self, ctx, user: discord.User):  # Target user
        # If not on cooldown
        if not await self.cooldown(ctx, ctx.author, "save", "check"):
            if not check_for_role(ctx.guild.id, ctx.author.id, "benevolent"):
                # Check for Benevolent role
                return await ctx.respond("You need to be the Benevolent Sheriff to use this command!", ephemeral=True)
            if check_for_role(ctx.guild.id, ctx.author.id, "dead"):
                # Prevent reviving if dead
                return await ctx.respond("You can't revive while dead!", ephemeral=True)
            if user == ctx.author:
                # Prevent self-revive
                return await ctx.respond("You can't revive yourself!", ephemeral=True)

            if check_for_role(ctx.guild.id, user.id, "dead"):  # If the user is dead
                # Set cooldown
                await self.cooldown(ctx, ctx.author, "save", "set")
                remove_role(ctx.guild.id, "dead", user.id)  # Remove dead role
                await ctx.respond(f"{ctx.author.mention} revived {user.mention}!")

            else:  # User is not dead
                await ctx.respond(f"{user.mention} is not dead!", ephemeral=True)

        else:  # On cooldown
            round_time = round(
                self.cooldowns[ctx.author.id]["save"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="revive", description="Revive yourself! (Purple Sheriff, has a 1/2 chance of losing the perk.)")
    async def afton(self, ctx):  # No target, self-revive
        if not check_for_role(ctx.guild.id, ctx.author.id, "purple"):
            # Check for Purple role
            return await ctx.respond("You need to be the Purple Sheriff to use this command!", ephemeral=True)

        if check_for_role(ctx.guild.id, ctx.author.id, "dead"):  # If the user is dead
            # Remove dead role
            remove_role(ctx.guild.id, "dead", ctx.author.id)
            await ctx.respond(f"{ctx.author.mention} revived themselves...")

            if random.choice([0, 1]) == 0:  # 50% chance to lose the perk
                # Remove purple role
                remove_role(ctx.guild.id, "purple", ctx.author.id)
                return await ctx.channel.send(f"...but lost their perk!")
            else:
                return await ctx.channel.send(f"...and kept their perk!")

        else:  # User is not dead
            await ctx.respond("You are not dead!", ephemeral=True)

    @game.command(name="reset", description="Reset the game.")
    async def reset(self, ctx,
                    clear_perks: discord.Option(bool, "Also clear all perks/roles?", default=False, required=False)):
        # Check for manager role OR Discord manage server permission
        if not (check_for_role(ctx.guild.id, ctx.author.id, "manager") or ctx.author.guild_permissions.manage_guild):
            return await ctx.respond("You can't reset the game!", ephemeral=True)

        # Clear dead role
        clear_role(ctx.guild.id, "dead")

        # Optionally clear all perks
        if clear_perks:
            for role_name in ["malevolent", "benevolent", "purple", "crazy", "tien"]:
                clear_role(ctx.guild.id, role_name)
            # Keep manager role intact

        # Clear cooldowns
        self.cooldowns.clear()

        embed = discord.Embed(title="RESET", color=discord.Color.gold())
        embed.set_image(
            url="https://media1.tenor.com/m/PYxHXyzRk4EAAAAd/xtale-reset-button.gif")

        if clear_perks:
            embed.description = "Game reset! All roles and cooldowns cleared."
        else:
            embed.description = "Game reset! Dead role and cooldowns cleared."

        await ctx.respond(embed=embed)

    @commands.Cog.listener()
    async def on_app_command_completion(self, ctx):
        if isinstance(ctx.command, discord.SlashCommand):
            print(
                f"{ctx.author} used /{ctx.command.qualified_name} in {ctx.guild.name}.")

    @commands.Cog.listener()
    async def on_application_command_error(self, ctx, error):
        if isinstance(error, commands.CheckFailure):
            await ctx.respond(f"❌ {str(error)}", ephemeral=True)
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.respond(f"❌ Missing argument: {error.param.name}", ephemeral=True)
        elif isinstance(error, commands.BadArgument):
            await ctx.respond("❌ Invalid argument type.", ephemeral=True)
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.respond(f"❌ This command is on cooldown. Try again in {round(error.retry_after)} seconds.", ephemeral=True)
        else:
            await ctx.respond("❌ An unexpected error occurred. Please try again later.", ephemeral=True)
            print(f"Error in command {ctx.command}: {error}")


def setup(bot):
    bot.add_cog(Roulette(bot))
