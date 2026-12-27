# cinematic-docu-style

An agent skill for planning, directing, scoring, animating, and verifying **Netflix-grade cinematic animated investigative documentaries & trailers** entirely in code — with **no AI video model** and **CPU-first** accessibility.

## Install

```bash
npx skills add HaroonBadshahAI/cinematic-docu-style
```

Or copy this folder into your agent's global skills directory (e.g., `~/.gemini/config/skills/cinematic-docu-style` or `~/.agents/skills/cinematic-docu-style`).

## What's Included
- **Full-Stack Directing & Netflix Investigative Blueprint** (`SKILL.md`, `references/directing.md`, `references/camera-light.md`, `references/characters.md`, `references/worlds.md`, `references/sound.md`, `references/typography.md`, `references/checking.md`)
- **Single-Emotion Control Table** (`assets/emotions.json`, including `haunting`, `dread`, `suspense`, `thrill`, `confrontation`, `shock`)
- **Continuous Character Motion & Acting** (`assets/characters.js`, `scripts/bvh2vrm.py`, `scripts/render_characters.py`) — VRM + CMU mocap with clip blending, eye micro-saccades, Dutch tilt, and 3D surface-normal relighting
- **Cinema Optics & Painterly Engine** (`scripts/painter.py`) — optimized exact 4-quadrant Kuwahara brush finish, 35mm film halation, subtle anamorphic edge chromatic fringe, `sweep_light`, `motes`, `parallax_fg`, `cam_move`, `whip_pan`, `wipe_pillar`, `wireframe_dissolve`, `rack_focus`, and split-tone grading
- **Broadcast Audio Pipeline** (`scripts/voice.py`, `scripts/orchestra.py`, `scripts/orchestra_bank.py`, `scripts/sfx.py`, `scripts/mix.py`, `scripts/loud.py`) — Kokoro + Praat emotional pitch direction with `—` internal pauses & de-esser, real CC0 VSCO 2 orchestral leitmotifs, auto-generated stereo SFX with Fincher/Reznor `sub_pressure` & J-cut pull-forward, and `-14 LUFS` mastering
- **Parallel Rendering & Two-Gate QA** (`scripts/render_parallel.py`, `scripts/verify.py`) — Gate 1 pre-flight + Gate 2 post-render loudness, ducking, SFX, frame integrity, and `contact.jpg` visual check
- **Optional Stylized 3D World Mode** (`references/stylized-3d-optional.md`)
