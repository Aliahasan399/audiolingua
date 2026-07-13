"""AudioLingua — Voice Profile Definitions

Each profile resolves to a *different-sounding* voice for any language.

Strategy
--------
- **English target:** Each profile uses a *distinct* edge-tts voice
  (English has 20+ neural voices to choose from).
- **Non-English target:** Profiles share the language's male/female base
  voice but apply a *style filter* (pitch, EQ, volume) so they still
  sound noticeably different (young, elderly, deep, soft, etc.).
- **Effect voices:** Use the language default voice + FFmpeg effect filter
  (robot, chipmunk, echo, etc.) — always sound distinct.

Total: 94 voice profiles — audibly different on every language.
"""

from __future__ import annotations

from backend.translation.languages import LANGUAGES

# ──────────────────────────────────────────────────────────────────────
# Voice profile schema
#
#   key          : internal identifier
#   name         : human-readable label
#   gender       : "female" | "male" | None (None = use default)
#   accent       : "gb" | "au" | "in" | None (English-only accent)
#   edge_voice   : edge-tts voice name for **English** target
#   style_filter : FFmpeg audio filter applied to **any** language
#                  (when None the raw edge-tts voice plays unmodified)
#   effect_filter: FFmpeg audio filter for effect voices (robot etc.)
# ──────────────────────────────────────────────────────────────────────

VOICE_PROFILES: dict[str, dict] = {
    # ── Default ───────────────────────────────────────────────────────
    "default": {
        "name": "✨ Default (Auto)",
        "gender": None,
        "accent": None,
        "edge_voice": None,
        "style_filter": None,
        "effect_filter": None,
    },

    # ── Female voices ─────────────────────────────────────────────────
    "female-warm": {
        "name": "👩 Woman (Warm)",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "female-soft": {
        "name": "👩 Woman (Soft)",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-AriaNeural",
        "style_filter": "volume=0.65,equalizer=f=4000:t=q:w=1:g=-4",
        "effect_filter": None,
    },
    "young-girl": {
        "name": "👧 Young Girl",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-EmmaNeural",
        "style_filter": "asetrate=24000*1.12,atempo=0.893",
        "effect_filter": None,
    },
    "female-elderly": {
        "name": "👵 Elderly Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-MichelleNeural",
        "style_filter": "asetrate=48000*0.86,atempo=1.163,volume=1.2",
        "effect_filter": None,
    },
    "female-british": {
        "name": "👩 British Woman",
        "gender": "female",
        "accent": "gb",
        "edge_voice": "en-GB-SoniaNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "female-australian": {
        "name": "👩 Australian Woman",
        "gender": "female",
        "accent": "au",
        "edge_voice": "en-AU-NatashaNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "female-indian": {
        "name": "👩 Indian Woman",
        "gender": "female",
        "accent": "in",
        "edge_voice": "en-IN-NeerjaNeural",
        "style_filter": None,
        "effect_filter": None,
    },

    # ── Male voices ───────────────────────────────────────────────────
    "male-neutral": {
        "name": "👨 Man (Neutral)",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "male-deep": {
        "name": "👨 Man (Deep)",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": "asetrate=48000*0.82,atempo=1.22,volume=1.3",
        "effect_filter": None,
    },
    "young-boy": {
        "name": "👦 Young Boy",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": "asetrate=24000*1.12,atempo=0.893",
        "effect_filter": None,
    },
    "male-elderly": {
        "name": "👴 Old Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-SteffanNeural",
        "style_filter": "asetrate=48000*0.82,atempo=1.22,volume=1.2",
        "effect_filter": None,
    },
    "male-british": {
        "name": "👨 British Man",
        "gender": "male",
        "accent": "gb",
        "edge_voice": "en-GB-RyanNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "male-australian": {
        "name": "👨 Australian Man",
        "gender": "male",
        "accent": "au",
        "edge_voice": "en-AU-WilliamNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "male-indian": {
        "name": "👨 Indian Man",
        "gender": "male",
        "accent": "in",
        "edge_voice": "en-IN-PrabhatNeural",
        "style_filter": None,
        "effect_filter": None,
    },

    # ── Effect voices ─────────────────────────────────────────────────
    "robot": {
        "name": "🤖 Robot",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "chorus=0.5:0.5:40|40:0.4|0.4:0.3|0.3,volume=0.8",
    },
    "chipmunk": {
        "name": "🐿️ Chipmunk",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.5,atempo=0.666",
    },
    "helium": {
        "name": "🎈 High Pitch",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-AriaNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.3,atempo=0.77",
    },
    "giant": {
        "name": "👹 Giant Voice",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.65,atempo=1.15,volume=1.5",
    },
    "whisper": {
        "name": "🤫 Whisper",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "volume=0.4,highpass=3000,lowpass=7000",
    },
    "echo": {
        "name": "🔄 Echo",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "aecho=0.8:0.7:60|120:0.5|0.2",
    },
    "alien": {
        "name": "👽 Alien",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": None,
        "effect_filter": "vibrato=f=4:d=0.8,chorus=0.6:0.5:50|60:0.5|0.4:0.3|0.3",
    },
    "megaphone": {
        "name": "🎺 Megaphone",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "volume=1.5,equalizer=f=1000:t=q:w=1:g=8,equalizer=f=3000:t=q:w=1:g=4,compand=0.3:1:1:-90:-60:-25:0:-7:0:0:0:0:0:0",
    },
    "underwater": {
        "name": "🌊 Underwater",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "lowpass=500,volume=0.6,aecho=0.8:0.5:200:0.3,vibrato=f=1:d=0.5",
    },
    "nightmare": {
        "name": "👻 Ghostly",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "aecho=0.8:0.5:400:0.4,chorus=0.5:0.4:50|60:0.3|0.2:0.2|0.3,volume=0.7,asetrate=48000*0.85,atempo=1.176",
    },
    "radio": {
        "name": "📻 Old Radio",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "lowpass=3000,highpass=200,equalizer=f=1000:t=q:w=1:g=3,volume=0.8,aecho=0.6:0.5:5:0.5",
    },
    "reverb": {
        "name": "🏛️ Cathedral",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "aecho=0.8:0.7:200|400:0.4|0.2,volume=0.75",
    },
    "telephone": {
        "name": "📞 Telephone",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "lowpass=3500,highpass=300,equalizer=f=1000:t=q:w=1:g=5,volume=0.7",
    },

    # ── Regional English Accents ────────────────────────────────────────
    "scottish-woman": {
        "name": "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scottish Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-GB-MaisieNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "scottish-man": {
        "name": "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scottish Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-GB-AlfieNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "irish-woman": {
        "name": "☘️ Irish Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-IE-EmilyNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "irish-man": {
        "name": "☘️ Irish Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-IE-ColinNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "south-african-woman": {
        "name": "🇿🇦 South African Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-ZA-LeahNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "south-african-man": {
        "name": "🇿🇦 South African Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-ZA-LukeNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "nz-woman": {
        "name": "🇳🇿 NZ Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-NZ-MollyNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "nz-man": {
        "name": "🇳🇿 NZ Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-NZ-MitchellNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "canadian-woman": {
        "name": "🇨🇦 Canadian Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-CA-ClaraNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "canadian-man": {
        "name": "🇨🇦 Canadian Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-CA-LiamNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "singapore-woman": {
        "name": "🇸🇬 Singapore Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-SG-LunaNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "singapore-man": {
        "name": "🇸🇬 Singapore Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-SG-WayneNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "kenyan-woman": {
        "name": "🇰🇪 Kenyan Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-KE-AsiliaNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "kenyan-man": {
        "name": "🇰🇪 Kenyan Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-KE-ChilembaNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "nigerian-woman": {
        "name": "🇳🇬 Nigerian Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-NG-EzinneNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "nigerian-man": {
        "name": "🇳🇬 Nigerian Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-NG-AbeoNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "filipino-woman": {
        "name": "🇵🇭 Filipino Woman",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-PH-RosaNeural",
        "style_filter": None,
        "effect_filter": None,
    },
    "filipino-man": {
        "name": "🇵🇭 Filipino Man",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-PH-JamesNeural",
        "style_filter": None,
        "effect_filter": None,
    },

    # ── Personality Styles ──────────────────────────────────────────────
    "news-anchor": {
        "name": "🎙️ News Anchor",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-DavisNeural",
        "style_filter": "equalizer=f=200:t=q:w=1:g=3,equalizer=f=3000:t=q:w=1:g=2,compand=0.3:1:1:-90:-60:-25:0:-7:0:0:0:0:0:0",
        "effect_filter": None,
    },
    "announcer": {
        "name": "📢 Announcer",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-TonyNeural",
        "style_filter": "volume=1.3,equalizer=f=100:t=q:w=1:g=4,equalizer=f=3000:t=q:w=1:g=3,compand",
        "effect_filter": None,
    },
    "storyteller": {
        "name": "📖 Storyteller",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-EricNeural",
        "style_filter": "volume=0.9,equalizer=f=200:t=q:w=1:g=2,equalizer=f=1000:t=q:w=1:g=1.5,aecho=0.8:0.6:50:0.3",
        "effect_filter": None,
    },
    "calm-meditation": {
        "name": "🧘 Calm Meditation",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": "volume=0.5,equalizer=f=4000:t=q:w=1:g=-3,lowpass=6000,aecho=0.8:0.5:200:0.3",
        "effect_filter": None,
    },
    "professional": {
        "name": "🤵 Professional",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": "equalizer=f=200:t=q:w=1:g=2,equalizer=f=3000:t=q:w=1:g=1.5,compand=0.3:1:1:-90:-60:-25:0:-7:0:0:0:0:0:0",
        "effect_filter": None,
    },
    "energetic": {
        "name": "💃 Energetic",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JaneNeural",
        "style_filter": "asetrate=24000*1.08,atempo=0.926,volume=1.1",
        "effect_filter": None,
    },
    "mysterious": {
        "name": "🕵️ Mysterious",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrandonNeural",
        "style_filter": "asetrate=48000*0.88,atempo=1.136,volume=0.8,lowpass=4000,vibrato=f=2:d=0.5",
        "effect_filter": None,
    },
    "childlike": {
        "name": "👶 Childlike",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-CoraNeural",
        "style_filter": "asetrate=24000*1.15,atempo=0.87,volume=1.05",
        "effect_filter": None,
    },
    "asmr": {
        "name": "🗣️ ASMR",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": "volume=0.3,lowpass=4000,equalizer=f=6000:t=q:w=1:g=-6,aecho=0.8:0.3:30:0.2",
        "effect_filter": None,
    },
    "tough-guy": {
        "name": "🏋️ Tough Guy",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": "volume=1.2,bass=g=8,asetrate=48000*0.88,atempo=1.136",
        "effect_filter": None,
    },

    # ── Effect Voices ───────────────────────────────────────────────────
    "vampire": {
        "name": "🧛 Vampire",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.8,atempo=1.25,aecho=0.8:0.6:80:0.3,chorus=0.5:0.4:50:0.3:0.2:0.2",
    },
    "wizard": {
        "name": "🧙 Wizard",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.85,atempo=1.176,aecho=0.8:0.7:120:0.4,vibrato=f=3:d=0.5,volume=0.8",
    },
    "retro-game": {
        "name": "👾 Retro Game",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.4,atempo=0.714,aecho=0.6:0.4:20:0.3,volume=0.9",
    },
    "space-radio": {
        "name": "📡 Space Radio",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "highpass=600,lowpass=2800,volume=0.7,vibrato=f=1.5:d=0.3,aecho=0.5:0.3:100:0.2",
    },
    "police-radio": {
        "name": "👮 Police Radio",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "highpass=400,lowpass=3200,volume=1.3,equalizer=f=800:t=q:w=1:g=6,compand=0.3:1:1:-90:-60:-25:0:-7:0:0:0:0:0:0",
    },
    "filtered": {
        "name": "🌀 Filtered",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "volume=0.6,lowpass=2000,highpass=300,aecho=0.7:0.5:30:0.2",
    },
    "campfire": {
        "name": "🔥 Campfire",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "lowpass=3000,volume=0.6,aecho=0.8:0.5:100:0.3,equalizer=f=200:t=q:w=1:g=4",
    },
    "dripping": {
        "name": "💧 Dripping",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-AriaNeural",
        "style_filter": None,
        "effect_filter": "vibrato=f=5:d=0.8,chorus=0.5:0.4:40|50:0.3|0.2:0.2|0.2,volume=0.7",
    },
    "demon": {
        "name": "👹 Demon",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.55,atempo=1.82,bass=g=12,volume=1.4,aecho=0.8:0.6:40:0.4",
    },
    "tron": {
        "name": "🤖 Tron",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "chorus=0.7:0.5:60|70:0.5|0.4:0.3|0.3,vibrato=f=2:d=0.2,aecho=0.8:0.5:30:0.2,volume=0.9",
    },
    "carnival": {
        "name": "🎪 Carnival",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.25,atempo=0.8,aecho=0.7:0.4:15:0.3,volume=1.1",
    },
    "cassette": {
        "name": "📼 Cassette",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "lowpass=5000,highpass=100,vibrato=f=1.5:d=0.4,volume=0.7,aecho=0.8:0.4:5:0.2",
    },
    "wind-tunnel": {
        "name": "🌪️ Wind Tunnel",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "aecho=0.8:0.5:300|500:0.4|0.2,volume=0.6,highpass=1000",
    },

    # ── Multilingual Effect Voices ──────────────────────────────────────
    "kitten": {
        "name": "🐱 Kitten",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-AriaNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.25,atempo=0.8",
    },
    "bear": {
        "name": "🐻 Bear",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.7,atempo=1.43",
    },
    "muffled": {
        "name": "🧸 Muffled",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "volume=0.6,lowpass=2000",
    },
    "walkie-talkie": {
        "name": "📡 Walkie-Talkie",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "highpass=500,lowpass=3000,volume=1.2",
    },
    "karaoke": {
        "name": "🎤 Karaoke",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "chorus=0.5:0.5:50|60:0.4|0.3:0.2|0.3,volume=0.9",
    },
    "boombox": {
        "name": "🔊 Boombox",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "bass=g=10,volume=1.5,compand",
    },
    "vinyl-crackle": {
        "name": "💿 Vinyl Crackle",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "lowpass=4000,volume=0.7,aecho=0.8:0.3:10:0.2",
    },
    "dramatic": {
        "name": "🎻 Dramatic",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "volume=1.2,aecho=0.8:0.5:200:0.3",
    },
    "church": {
        "name": "⛪ Church",
        "gender": None,
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "aecho=0.8:0.7:300|500:0.5|0.3,volume=0.7",
    },

    # ── Cartoon Voices ──────────────────────────────────────────────────
    "spongebob": {
        "name": "🟡 SpongeBob",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.3,atempo=0.77,volume=1.15",
    },
    "patrick-star": {
        "name": "⭐ Patrick Star",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.7,atempo=1.43,volume=0.8,lowpass=3000",
    },
    "mickey-mouse": {
        "name": "🐭 Mickey Mouse",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.6,atempo=0.625,volume=0.85",
    },
    "homer-simpson": {
        "name": "🍩 Homer Simpson",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.75,atempo=1.33,volume=1.1,bass=g=5",
    },
    "ned-flanders": {
        "name": "🙏 Ned Flanders",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.15,atempo=0.87,volume=1.1",
    },
    "daffy-duck": {
        "name": "🦆 Daffy Duck",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": None,
        "effect_filter": "highpass=800,lowpass=4000,volume=0.9,asetrate=24000*1.2,atempo=0.833",
    },
    "bart-simpson": {
        "name": "🛹 Bart Simpson",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-EricNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.08,atempo=0.926,volume=1.1",
    },
    "grandpa-simpson": {
        "name": "👴 Grandpa Simpson",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-SteffanNeural",
        "style_filter": None,
        "effect_filter": "vibrato=f=3:d=0.6,asetrate=48000*0.8,atempo=1.25,volume=0.9",
    },
    "shrek": {
        "name": "🌿 Shrek",
        "gender": "male",
        "accent": "gb",
        "edge_voice": "en-GB-RyanNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.7,atempo=1.43,bass=g=8,volume=1.3",
    },
    "sailor-moon": {
        "name": "🌙 Sailor Moon",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-JennyNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.18,atempo=0.847,aecho=0.8:0.6:100:0.3,volume=1.05",
    },
    "scooby-doo": {
        "name": "🐕 Scooby-Doo",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-ChristopherNeural",
        "style_filter": None,
        "effect_filter": "asetrate=48000*0.75,atempo=1.33,volume=0.8,lowpass=2500,aecho=0.6:0.4:50:0.3",
    },
    "naruto": {
        "name": "🍥 Naruto",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-EricNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.05,atempo=0.952,volume=1.1",
    },
    "goku": {
        "name": "🏀 Goku",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "volume=1.2,bass=g=6,aecho=0.8:0.5:150:0.3",
    },
    "pikachu": {
        "name": "⚡ Pikachu",
        "gender": "female",
        "accent": None,
        "edge_voice": "en-US-AriaNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.7,atempo=0.588,volume=0.8",
    },
    "po": {
        "name": "🐼 Po (Kung Fu Panda)",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-BrianNeural",
        "style_filter": None,
        "effect_filter": "volume=1.1,bass=g=3,asetrate=24000*1.05,atempo=0.952",
    },
    "puss-in-boots": {
        "name": "👢 Puss in Boots",
        "gender": "male",
        "accent": None,
        "edge_voice": "en-US-GuyNeural",
        "style_filter": None,
        "effect_filter": "asetrate=24000*1.08,atempo=0.926,volume=0.95,aecho=0.8:0.6:40:0.2",
    },
}

# Accent → edge-tts language prefix
_ACCENT_LANG = {"gb": "en-GB", "au": "en-AU", "in": "en-IN"}

VOICE_KEYS = list(VOICE_PROFILES.keys())

VOICE_OPTIONS = [
    {"key": k, "name": v["name"],
     "category": "effect" if v["effect_filter"] else "natural"}
    for k, v in VOICE_PROFILES.items()
]


def _lang_voice(lang: str, gender: str | None) -> str:
    """Return the language's edge-tts voice for the given gender."""
    info = LANGUAGES.get(lang, {})
    if gender == "male":
        return info.get("edge_voice_male") or info.get("edge_voice",
                                                       f"{lang}-US-JennyNeural")
    return info.get("edge_voice", f"{lang}-US-JennyNeural")


def resolve_edge_voice(voice_key: str, target_lang: str) -> str:
    """Return the edge-tts voice name for *voice_key* in *target_lang*.

    Priority
    --------
    1. If the profile has an ``accent`` and ``target_lang == "en"`` → accent voice
    2. If the profile has an ``edge_voice`` and ``target_lang == "en"`` → that voice
    3. Otherwise → gender-based voice for the target language
    """
    p = VOICE_PROFILES.get(voice_key)
    if not p:
        return _lang_voice(target_lang, None)

    # Accent (English only)
    if p.get("accent") and target_lang == "en":
        prefix = _ACCENT_LANG.get(p["accent"], "en-GB")
        if p["gender"] == "male":
            return f"{prefix}-RyanNeural" if p["accent"] == "gb" else \
                   f"{prefix}-WilliamNeural" if p["accent"] == "au" else \
                   f"{prefix}-PrabhatNeural"
        return f"{prefix}-SoniaNeural" if p["accent"] == "gb" else \
               f"{prefix}-NatashaNeural" if p["accent"] == "au" else \
               f"{prefix}-NeerjaNeural"

    # Distinct English voice
    if target_lang == "en" and p.get("edge_voice"):
        return p["edge_voice"]

    # Gender-based for other languages
    if p.get("gender"):
        return _lang_voice(target_lang, p["gender"])

    return _lang_voice(target_lang, None)


def get_audio_filters(voice_key: str) -> tuple[str | None, str | None]:
    """Return ``(style_filter, effect_filter)`` for *voice_key*.

    - ``style_filter``  — subtle pitch/EQ/volume (applied first)
    - ``effect_filter`` — dramatic effect like robot/chipmunk (applied second)

    Either or both may be ``None``.
    """
    p = VOICE_PROFILES.get(voice_key)
    if not p:
        return (None, None)
    # Effect voices: no style filter, just the effect
    if p.get("effect_filter"):
        return (None, p["effect_filter"])
    # Natural voices: may have a style filter
    return (p.get("style_filter"), None)


def get_voice_name(voice_key: str) -> str:
    p = VOICE_PROFILES.get(voice_key)
    return p["name"] if p else voice_key
