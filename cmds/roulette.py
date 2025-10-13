import discord, random, asyncio, time
from discord.ext import commands
from database import get_collection

database = get_collection("config")

# Load config documents safely. When the DB or documents are missing this prevents
# a 'NoneType' object is not subscriptable error during module import.
_roles_doc = database.find_one({"_id": "roles"}) or {}
ROLE_IDS = {
    "malevolent":_roles_doc.get("malevolent", 0),
    "benevolent":_roles_doc.get("benevolent", 0),
    "purple":_roles_doc.get("purple", 0),
    "crazy":_roles_doc.get("crazy", 0),
    "tien":_roles_doc.get("tien", 0),
    "dead":_roles_doc.get("dead", 0),
    "admin":_roles_doc.get("admin", 0),
}

print(ROLE_IDS) # Debug print to verify role IDs are loaded correctly

_dead_doc = database.find_one({"_id": "kill_gifs"}) or {}
dead_gifs = _dead_doc.get("gifs", [])

_alive_doc = database.find_one({"_id": "miss_gifs"}) or {}
alive_gifs = _alive_doc.get("gifs", [])

cooldown_times = database.find_one({"_id": "cooldown_times"}) or {}


class Roulette(commands.Cog, name="Russian Roulette"):
    def __init__(self, bot):
        self.bot = bot 
        self.cooldowns = {} # {user_id: {command_name: timestamp}}; Resets on bot restart
     
    game = discord.SlashCommandGroup("roulette", "Roulette commands") # Main command group

    async def cog_check(self, ctx):
        if ctx.guild is None:
            raise commands.NoPrivateMessage()  # Block all commands in DMs
        return True
    
    async def dead_check(ctx):
        if ctx.author in ctx.guild.get_role(ROLE_IDS["dead"]).members:
            raise commands.CheckFailure("You are already dead, silly. You can't run this command.") # Dead users can't run commands
        return True
    
    async def cooldown(self, ctx, user: discord.Member, command: str, action: str):
        if action.lower() == "set": # Set cooldown
            self.cooldowns[user.id][command] = time.time() + cooldown_times.get(command, 0)
 
        elif action.lower() == "remove": # Remove specific command cooldown
            self.cooldowns[user.id].pop(command, None)

        elif action.lower() == "clear": # Clear all cooldowns for user
            self.cooldowns.pop(user.id, None)

        elif action.lower() == "check": # Check if on cooldown
            if user.id not in self.cooldowns:
                self.cooldowns[user.id] = {}
            if command in self.cooldowns[user.id]:
                print(self.cooldowns[user.id][command])
                if time.time() < self.cooldowns[user.id][command]:
                    return True
            return False
        
    async def perk_check(self, ctx, user: discord.Member): # Check which perks the user has
        perk_list = []
        for perk, role_id in ROLE_IDS.items():
            role = ctx.guild.get_role(role_id)
            if role and user in role.members:
                perk_list.append(perk)
        return perk_list if perk_list else None

    

    @game.command(name="shoot", description="Shoot someone!")
    @commands.check(dead_check)
    async def shoot(self, ctx, user: discord.User): # Target user
        if not await self.cooldown(ctx, ctx.author, "shoot", "check"): # If not on cooldown
            await ctx.respond(f"{ctx.author.mention} loads a bullet, targeting {user.mention}!")
            await self.cooldown(ctx, ctx.author, "shoot", "set") # Set cooldown
        
            chambers = [0] * 4 + [1] 
            random.shuffle(chambers) # 1 in 5 chance to die
            
            await asyncio.sleep(2)

            if chambers[0] == 1: # Live bullet
                embed = discord.Embed(title="BANG!", description=f"{user.mention} bit the dust!", color=discord.Color.red())
                embed.set_image(url=random.choice(dead_gifs))
                await ctx.send(embed=embed)
                await user.add_roles(ctx.guild.get_role(ROLE_IDS["dead"]))

            else: # Empty chamber
                embed = discord.Embed(title="Click!", description=f"{user.mention} survived!", color=discord.Color.green())
                embed.set_image(url=random.choice(alive_gifs))
                await ctx.send(embed=embed)

        else: # On cooldown
            round_time = round(self.cooldowns[ctx.author.id]["shoot"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="bigshot", description="Charge up and shoot two users at once! (Malevolent Sheriff)")
    @commands.check(dead_check)
    async def bigshot(self, ctx, user1: discord.User, user2: discord.User): # Target two users
        if not await self.cooldown(ctx, ctx.author, "bigshot", "check"): # If not on cooldown
            if "malevolent" not in await self.perk_check(ctx, ctx.author): return await ctx.respond("You need to be the Malevolent Sheriff to use this command!", ephemeral=True) # Check for Malevolent role
            if user1.id == user2.id: return await ctx.respond("You can't shoot the same person twice!", ephemeral=True) # Prevent shooting the same user

            await ctx.respond(f"{ctx.author.mention} loads up, aiming at {user1.mention} and {user2.mention}!")
            await self.cooldown(ctx, ctx.author, "bigshot", "set")

            chambers = [0] * 2 + [1]
            random.shuffle(chambers) # 1 in 3 chance to die

            await asyncio.sleep(2)

            if chambers[0] == 1: # Live bullets
                embed = discord.Embed(title="BANG!", description=f"{user1.mention} and {user2.mention} disappeared!", color=discord.Color.red())
                embed.set_image(url=random.choice(dead_gifs))
                await ctx.send(embed=embed)
                await user1.add_roles(ctx.guild.get_role(ROLE_IDS["dead"]))
                await user2.add_roles(ctx.guild.get_role(ROLE_IDS["dead"]))

            else: # Empty chambers
                embed = discord.Embed(title="Click!", description=f"{user1.mention} and {user2.mention} survived!", color=discord.Color.green())
                embed.set_image(url=random.choice(alive_gifs))
                await ctx.send(embed=embed)

        else: # On cooldown
            round_time = round(self.cooldowns[ctx.author.id]["bigshot"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="save", description="Revive someone! (Benevolent Sheriff, can't revive yourself or while dead)")
    async def save(self, ctx, user: discord.User): # Target user
        if not await self.cooldown(ctx, ctx.author, "revive", "check"): # If not on cooldown
            if "benevolent" not in await self.perk_check(ctx, ctx.author): return await ctx.respond("You need to be the Benevolent Sheriff to use this command!", ephemeral=True) # Check for Benevolent role
            if ctx.author in ctx.guild.get_role(ROLE_IDS["dead"]).members: return await ctx.respond("You can't revive while dead!", ephemeral=True) # Prevent reviving if dead
            if user == ctx.author: return await ctx.respond("You can't revive yourself!", ephemeral=True) # Prevent self-revive

            if user in ctx.guild.get_role(ROLE_IDS["dead"]).members: # If the user is dead
                await self.cooldown(ctx, ctx.author, "revive", "set") # Set cooldown
                await user.remove_roles(ctx.guild.get_role(ROLE_IDS["dead"])) # Remove dead role
                await ctx.respond(f"{ctx.author.mention} revived {user.mention}!")

            else: # User is not dead
                await ctx.respond(f"{user.mention} is not dead!", ephemeral=True) 

        else: # On cooldown
            round_time = round(self.cooldowns[ctx.author.id]["revive"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="revive", description="Revive yourself! (Purple Sheriff, has a 1/2 chance of losing the perk.)")
    async def afton(self, ctx): # No target, self-revive
        if "purple" not in await self.perk_check(ctx, ctx.author): return await ctx.respond("You need to be the Purple Sheriff to use this command!", ephemeral=True) # Check for Purple role
        
        if ctx.author in ctx.guild.get_role(ROLE_IDS["dead"]).members: # If the user is dead
            await ctx.author.remove_roles(ctx.guild.get_role(ROLE_IDS["dead"]))
            await ctx.respond(f"{ctx.author.mention} revived themselves...")

            if random.choice([0, 1]) == 0: # 50% chance to lose the perk
                await ctx.author.remove_roles(ctx.guild.get_role(ROLE_IDS["purple"])) # Remove purple role
                return await ctx.channel.send(f"...but lost their perk!")
            else: 
                return await ctx.channel.send(f"...and kept their perk!")
            
        else: # User is not dead
            await ctx.respond("You are not dead!", ephemeral=True)

    @game.command(name="gambit", description="Select 5 people and spin the chamber! (Crazy Sheriff)")
    @commands.check(dead_check) 
    async def gambit(self, ctx, user1: discord.Member, user2: discord.Member, user3: discord.Member, user4: discord.Member, user5: discord.Member): # Target five users
        if not await self.cooldown(ctx, ctx.author, "gambit", "check"): # If not on cooldown
            if "crazy" not in await self.perk_check(ctx, ctx.author): return await ctx.respond("You need to be the Crazy Sheriff to use this command!", ephemeral=True) # Check for Crazy role
            
            users = [user1, user2, user3, user4, user5, ctx.author] # Include the command user in the selection
            if len(users) != len(set(users)): # Check for duplicates
                return await ctx.respond("You can't select the same person twice!", ephemeral=True)
                
            await self.cooldown(ctx, ctx.author, "gambit", "set") # Set cooldown
            await ctx.respond(f"{ctx.author.mention} spins the chamber...!")
            await asyncio.sleep(2)

            bullet = random.choice(users) # Randomly select one user to die
            embed = discord.Embed(title="BANG!", description=f"{bullet.mention} was disintegrated!", color=discord.Color.red())
            embed.set_image(url=random.choice(dead_gifs))
            await ctx.send(bullet.mention, embed=embed)
            await bullet.add_roles(ctx.guild.get_role(ROLE_IDS["dead"]))

        else: # On cooldown
            round_time = round(self.cooldowns[ctx.author.id]["gambit"] - time.time())
            await ctx.respond(f"You need to wait {round_time} seconds before using this command again.", ephemeral=True)

    @game.command(name="chiaoutzu", description="Suicide, but you take someone's life with yourself! (Tien Sheriff)")
    async def boom(self, ctx, user1: discord.Member, user2: discord.Member): # Target two users
        if "tien" not in await self.perk_check(ctx, ctx.author): return await ctx.respond("You need to be the Tien Sheriff to use this command!", ephemeral=True) # Check for Tien role
        if user1.id == user2.id: return await ctx.respond("You can't select the same person twice! They are gonna die anyway", ephemeral=True) # Check for same user
        
        await user1.add_roles(ctx.guild.get_role(ROLE_IDS["dead"])) # First user always dies
        await ctx.author.add_roles(ctx.guild.get_role(ROLE_IDS["dead"])) # Command user always dies
        
        embed = discord.Embed(title="BANG!", description=f"{ctx.author.mention} killed themselves, taking {user1.mention} with them!", color=discord.Color.red())
        embed.set_image(url=random.choice(dead_gifs))
        await ctx.respond(user1.mention, embed=embed)

        await ctx.send(f"And...") 

        if random.choice([0, 1]) == 0: # 50% chance for second user to die
            embed = discord.Embed(title="BANG!", description=f"{user2.mention} was disintegrated!", color=discord.Color.red())
            embed.set_image(url=random.choice(dead_gifs))
            await ctx.send(user2.mention, embed=embed)
            await user2.add_roles(ctx.guild.get_role(ROLE_IDS["dead"]))
        else:
            embed = discord.Embed(title="Click!", description=f"{user2.mention} survived!", color=discord.Color.green())
            embed.set_image(url=random.choice(alive_gifs))
            await ctx.send(user2.mention, embed=embed)

    @game.command(name="reset", description="Reset the game.")
    async def reset(self, ctx): # No target, global reset
        if ctx.author not in ctx.guild.get_role(ROLE_IDS["admin"]).members: return await ctx.respond("You can't reset the game!", ephemeral=True) # Check for admin role
        for member in ctx.guild.get_role(ROLE_IDS["dead"]).members: await member.remove_roles(ctx.guild.get_role(ROLE_IDS["dead"])) # Remove all members from dead role
        self.cooldowns.clear() # Remove cooldowns
        embed = discord.Embed(title="RESET", color=discord.Color.gold())
        embed.set_image(url="https://media1.tenor.com/m/PYxHXyzRk4EAAAAd/xtale-reset-button.gif")
        await ctx.respond(embed=embed)

    @commands.Cog.listener()
    async def on_app_command_completion(self, ctx):
        if isinstance(ctx.command, discord.SlashCommand):
            print(f"{ctx.author} used /{ctx.command.qualified_name} in {ctx.guild.name}.")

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
