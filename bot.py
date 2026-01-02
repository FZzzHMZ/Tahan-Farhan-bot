# by Fazer
# pip install -U discord.py
import os, json, time, re, random, asyncio
import discord
from discord.ext import commands

CFG="cfg.json"; D={"log":0,"stats":{}}; VJ={}
load=lambda: (D.update(json.load(open(CFG,"r",encoding="utf-8"))) if os.path.exists(CFG) else None) or D
save=lambda: open(CFG,"w",encoding="utf-8").write(json.dumps(D,ensure_ascii=False))
sec=lambda s: (lambda m: int(m[1])*{"s":1,"m":60,"h":3600,"d":86400}[m[2]] if m else 0)(re.fullmatch(r"(\d+)([smhd])", s.strip().lower()))

intents=discord.Intents.default(); intents.message_content=True; intents.members=True; intents.voice_states=True; intents.guilds=True
bot=commands.Bot(command_prefix="+", intents=intents)

async def lg(g, m):
    ch=g.get_channel(int(load().get("log",0) or 0))
    if ch: await ch.send(m)

def st(uid): return D.setdefault("stats",{}).setdefault(str(uid),{"msg":0,"vc":0})

@bot.event
async def on_ready(): load()

@bot.event
async def on_message(m):
    if m.guild and not m.author.bot:
        load(); st(m.author.id)["msg"]+=1; save()
    await bot.process_commands(m)

@bot.event
async def on_voice_state_update(u,b,a):
    if u.bot or not u.guild: return
    load(); k=(u.guild.id,u.id); now=time.time()
    if not b.channel and a.channel: VJ[k]=now
    if b.channel and not a.channel and k in VJ:
        st(u.id)["vc"]+=int(now-VJ.pop(k)); save()

@bot.command()
@commands.has_permissions(manage_guild=True)
async def log(ctx, channel:discord.TextChannel=None):
    load(); D["log"]=(channel or ctx.channel).id; save()
    await ctx.reply(f"🧾 Logs -> {(channel or ctx.channel).mention}")

@bot.command()
@commands.has_permissions(manage_channels=True)
async def lock(ctx, channel:discord.TextChannel=None):
    ch=channel or ctx.channel
    await ch.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.reply(f"🔒 {ch.mention} lock."); await lg(ctx.guild,f"🔒 LOCK {ch.mention} • {ctx.author.mention}")

@bot.command()
@commands.has_permissions(manage_channels=True)
async def unlock(ctx, channel:discord.TextChannel=None):
    ch=channel or ctx.channel
    await ch.set_permissions(ctx.guild.default_role, send_messages=None)
    await ctx.reply(f"🔓 {ch.mention} unlock."); await lg(ctx.guild,f"🔓 UNLOCK {ch.mention} • {ctx.author.mention}")

@bot.command(name="refaire")
@commands.has_permissions(manage_channels=True)
async def refaire(ctx, channel:discord.TextChannel=None):
    ch=channel or ctx.channel
    new=await ch.clone(reason=f"refaire by {ctx.author}"); await new.edit(position=ch.position)
    await ch.delete(reason=f"refaire by {ctx.author}")
    await new.send("✅ Salon recréé."); await lg(ctx.guild,f"🧱 REFAIRE #{ch.name} -> {new.mention} • {ctx.author.mention}")

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member:discord.Member, *, reason="Aucune raison"):
    await member.ban(reason=reason); await ctx.reply(f"⛔ {member} banni. ({reason})")
    await lg(ctx.guild,f"⛔ BAN {member.mention} • {ctx.author.mention} — {reason}")

@bot.command(name="addr")
@commands.has_permissions(manage_roles=True)
async def addr(ctx, member:discord.Member, role:discord.Role):
    await member.add_roles(role, reason=f"addr by {ctx.author}")
    await ctx.reply(f"✅ {role.mention} ajouté à {member.mention}")
    await lg(ctx.guild,f"✅ ROLE+ {role.mention} -> {member.mention} • {ctx.author.mention}")

@bot.command(name="su")
async def su(ctx, member:discord.Member=None):
    load(); u=member or ctx.author; s=st(u.id)
    await ctx.reply(f"📊 **Stats {u}** — messages: `{s['msg']}` • vocal: `{s['vc']//60}m {s['vc']%60}s`")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, n:int=0):
    n = max(0, min(200, n or 0))
    if n<=0: return await ctx.reply("🧹 Utilise: `+clear 50` ou `+clear50`", delete_after=5)
    await ctx.message.delete()
    deleted = await ctx.channel.purge(limit=n)
    await ctx.send(f"🧹 {len(deleted)} messages supprimés.", delete_after=3)
    await lg(ctx.guild,f"🧹 CLEAR {ctx.channel.mention} • {ctx.author.mention} — {len(deleted)}")

@bot.command()
@commands.has_permissions(manage_guild=True)
async def giveaway(ctx, duration:str, *, prize:str):
    t=sec(duration)
    if t<=0: return await ctx.reply("⏳ Format: `+giveaway 10m Nitro` (s/m/h/d)")
    msg=await ctx.send(f"🎉 **GIVEAWAY** 🎉\n🎁 **{prize}**\nRéagis avec 🎉 | Fin dans **{duration}**")
    await msg.add_reaction("🎉"); await lg(ctx.guild,f"🎉 GIVEAWAY • {ctx.author.mention} — {prize} ({duration})")
    await asyncio.sleep(t); msg=await ctx.channel.fetch_message(msg.id)
    users=[u async for u in msg.reactions[0].users() if not u.bot]
    win=random.choice(users) if users else None
    await ctx.send(f"🏆 Gagnant: {win.mention if win else 'personne'} — **{prize}**")
    await lg(ctx.guild,f"🏆 GIVEAWAY FIN • gagnant: {win} — {prize}")

@bot.event
async def on_message_edit(before, after):
    if after.guild and not after.author.bot and before.content != after.content:
        await lg(after.guild, f"✏️ EDIT {after.channel.mention} • {after.author.mention}\n`{before.content[:150]}` -> `{after.content[:150]}`")

@bot.event
async def on_command_error(ctx, e):
    if isinstance(e, commands.CommandNotFound):
        m=re.fullmatch(r"\+clear(\d{1,3})", ctx.message.content.strip().lower())
        if m and ctx.author.guild_permissions.manage_messages:
            ctx.command=bot.get_command("clear")
            return await clear(ctx, int(m.group(1)))
    if isinstance(e, commands.MissingPermissions): return await ctx.reply("❌ Permissions manquantes.", delete_after=4)
    if isinstance(e, commands.BadArgument): return await ctx.reply("❌ Argument invalide.", delete_after=4)

bot.run(os.getenv("Token ici"))
