# AI Animation Studio - 3D Blender Pipeline

Automated 3D animated short movie generator (~1 minute) using **Blender headless rendering** with blocky cubic characters (dikotaku style).

## 🏗️ Architecture

```
GitHub Actions (Ubuntu)
├── Blender 3.x (headless via xvfb-run)
│   ├── Import GLB character models
│   ├── Setup 3D environment (walls, ground, lighting)
│   ├── Procedural character animation (walk, talk, shocked, etc.)
│   ├── Camera animation (zoom, pan, orbit)
│   └── Render to MP4 clip per scene (EEVEE engine)
├── Edge-TTS (Indonesian voiceover)
├── Procedural BGM generator (WAV)
├── FFmpeg (subtitle burn, audio mix, concat)
└── Telegram Bot (deliver video + draft approval)
```

## 🎮 Characters (GLB Models)

| Character | Description |
|-----------|-------------|
| Kotak_Bimo | Main male character (blocky boy) |
| Kotak_Boti | Robot sidekick |
| Kotak_Oyen | Orange cat (comic relief) |
| Kotak_PakJoko | Teacher / adult figure |
| Kotak_Sari | Female character (blocky girl) |

## 🎬 How It Works

1. **Scriptwriter** generates 10-scene story (AI or curated)
2. **Art Director** locks visual consistency
3. **Voiceover** generates Indonesian narration (Edge-TTS)
4. **3D Animator** renders each scene in Blender:
   - Auto-detects animation action from visual prompt
   - Auto-detects environment from scene description
   - Auto-selects characters based on context
   - Renders 5-7 second 3D video clip per scene
5. **Sound Designer** creates procedural BGM
6. **Video Editor** burns subtitles, mixes audio, concatenates
7. **Telegram Sender** delivers final video

## 🚀 Usage

### Run Workflow (GitHub Actions)

1. Go to **Actions** tab → **AI Studio 24/7 Video Generator**
2. Click **Run workflow**
3. Choose mode:
   - `series` → Multi-part with draft approval via Telegram
   - `standalone` → Single video, auto-generated
4. Select style `blender-3d` for 3D animation
5. Wait ~10-15 minutes for rendering

### Series Mode (Ber-Part)

- Bot sends 3 draft script options to Telegram
- User picks one via inline buttons
- Video is produced and sent back to Telegram
- Story memory is saved for continuity

## 📁 Project Structure

```
AI Studio/
├── .github/workflows/ai_studio.yml    # GitHub Actions workflow
├── scripts/
│   └── render_scene.py                # Blender headless 3D render script
├── assets/
│   └── characters/                    # GLB 3D models
│       ├── Kotak_Bimo.glb
│       ├── Kotak_Boti.glb
│       ├── Kotak_Oyen.glb
│       ├── Kotak_PakJoko.glb
│       └── Kotak_Sari.glb
├── agents/
│   ├── ideator.py                     # Story idea generator
│   ├── scriptwriter.py                # Script writer (AI + curated)
│   ├── art_director.py                # Visual consistency lock
│   ├── voiceover.py                   # Edge-TTS dubbing
│   ├── animator.py                    # 3D Blender renderer
│   ├── sound_designer.py              # Procedural BGM
│   ├── video_editor.py                # FFmpeg post-production
│   ├── telegram_sender.py             # Telegram delivery
│   └── series_manager.py              # Serial memory management
├── config.py                          # Configuration & presets
├── studio.py                          # Main orchestrator
├── series/                            # Serial memory files
│   └── aura_kosong.json
└── requirements.txt
```

## ⚙️ Configuration

- **Resolution:** 720x1280 (9:16 portrait)
- **FPS:** 30
- **Render Engine:** EEVEE (fast, GPU-free)
- **Render Quality:** 32 TAA samples
- **Per-scene render time:** ~15-30 seconds on GitHub Actions
- **Total pipeline time:** ~10-15 minutes for 10 scenes

## 💰 Cost

**100% FREE** — No paid APIs, no subscriptions.
- Blender: Open source
- Edge-TTS: Free Microsoft service
- FFmpeg: Open source
- GitHub Actions: Free tier (2000 min/month)
- Telegram Bot: Free
