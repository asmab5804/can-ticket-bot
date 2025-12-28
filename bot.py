import discord
import os
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import time
import random
from datetime import datetime

# Configuration
TOKEN = os.environ.get("DISCORD_TOKEN")
CHANNEL_ID = int(os.environ.get("CHANNEL_ID"))
URL = "https://tickets.cafonline.com/fr"

# Client Discord
intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

# --- Fonctions de surveillance ---
async def check_tickets():
    """Vérifie la disponibilité des billets"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept-Language': 'fr-FR,fr;q=0.9'
        }
        
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(URL, timeout=10) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Recherche de billets
                    page_text = soup.get_text().lower()
                    keywords = ['billet', 'ticket', 'acheter', 'buy', 'available', 'disponible']
                    
                    if any(keyword in page_text for keyword in keywords):
                        return True, "Billets potentiellement disponibles"
                    
                    # Recherche de boutons
                    buy_buttons = soup.find_all(['a', 'button'], string=lambda x: x and any(
                        kw in x.lower() for kw in ['acheter', 'buy', 'get ticket']
                    ))
                    
                    if buy_buttons:
                        return True, f"{len(buy_buttons)} bouton(s) d'achat trouvé(s)"
                    
                    return False, "Aucun billet détecté"
                else:
                    return False, f"Erreur HTTP {response.status}"
                    
    except Exception as e:
        return False, f"Erreur: {str(e)}"

# --- Boucle de surveillance ---
async def monitoring_loop():
    """Boucle principale de surveillance"""
    await client.wait_until_ready()
    channel = client.get_channel(CHANNEL_ID)
    
    if not channel:
        print("❌ Channel non trouvé!")
        return
    
    print("✅ Surveillance démarrée")
    already_alerted = False
    
    while not client.is_closed():
        try:
            available, message = await check_tickets()
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            print(f"[{timestamp}] {message}")
            
            if available and not already_alerted:
                embed = discord.Embed(
                    title="🎫 BILLETS DISPONIBLES !",
                    description="Des billets semblent être disponibles sur le site CAF !",
                    color=0x00ff00,
                    timestamp=datetime.now()
                )
                embed.add_field(name="Statut", value=message, inline=False)
                embed.add_field(name="Lien", value=f"[Site officiel]({URL})", inline=False)
                embed.set_footer(text="Bot de surveillance CAF")
                
                await channel.send(content="@here 🚨 **ALERTE BILLETS !**", embed=embed)
                already_alerted = True
                print("🚨 Alerte envoyée sur Discord!")
            
            elif not available:
                already_alerted = False
            
            # Attente aléatoire entre 4 et 7 minutes
            wait_time = random.randint(240, 420)
            await asyncio.sleep(wait_time)
            
        except Exception as e:
            print(f"❌ Erreur dans la boucle: {e}")
            await asyncio.sleep(60)

# --- Événements Discord ---
@client.event
async def on_ready():
    print(f"✅ Bot connecté: {client.user.name}")
    print(f"🆔 ID: {client.user.id}")
    print(f"🌐 Surveille: {URL}")
    
    # Démarrer la surveillance
    client.loop.create_task(monitoring_loop())
    
    # Message de démarrage
    channel = client.get_channel(CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="🤖 Bot CAF Activé",
            description=f"Surveillance de [tickets.cafonline.com]({URL})",
            color=0x7289da,
            timestamp=datetime.now()
        )
        embed.add_field(name="Statut", value="✅ En ligne", inline=True)
        embed.add_field(name="Intervalle", value="4-7 min", inline=True)
        embed.set_footer(text="Les alertes seront envoyées ici")
        
        await channel.send(embed=embed)

@client.event
async def on_message(message):
    if message.author == client.user:
        return
    
    if message.content.lower() == "!status":
        embed = discord.Embed(
            title="📊 Statut du Bot CAF",
            description="Service de surveillance de billets",
            color=0x00ff00
        )
        embed.add_field(name="En ligne depuis", value=time.strftime("%H:%M:%S"), inline=True)
        embed.add_field(name="Site surveillé", value=URL, inline=True)
        embed.add_field(name="Ping", value=f"{round(client.latency * 1000)}ms", inline=True)
        
        await message.channel.send(embed=embed)

# --- Point d'entrée ---
if __name__ == "__main__":
    print("🚀 Démarrage du bot CAF sur Render...")
    client.run(TOKEN)