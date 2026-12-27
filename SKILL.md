---
name: cinematic-docu-style
description: Plan, make and check a cinematic animated investigation documentary or trailer in code, with no paid video model. Covers directing, screenplay, characters that walk, run, jump, grab, type, sleep and fight, painted worlds, camera, lighting, transitions, emotional voiceover, matching music, sound effects, balanced mix and in-scene typography. Use whenever the user asks for a documentary, chapter, trailer, cinematic scene or film test, or asks to fix its voice, music, balance, characters, camera or captions, even if they do not name this skill.
---

# Cinematic documentary

The result is a film. Not a slideshow, an app demo, an explainer or a fairy tale. This skill holds the craft, never a story: subject, people, places and words come from the current brief only.

## Two gates that cannot be skipped

**Gate 1, before anything is rendered.** Write `plan.json` (copy `assets/plan.example.json`), then run `python3 scripts/verify.py pre plan.json`. On FAIL, fix the plan, not the checker.
**Gate 2, before anything is sent.** Run `python3 scripts/verify.py post plan.json film.mp4 mixdir [asrdir]`, then open `contact.jpg` and look at every picture. On FAIL, nothing is sent, not even "as a draft".

Every video sent, including a 10-second test, has **voiceover + music + sound effects** together. A silent or music-only test was the worst mistake made with this style.

## Full-stack rule (NOTHING in the core craft is optional)
Act as a **one-person prestige documentary studio** (director, screenwriter, cinematographer, lighting director, animator, composer, sound designer, editor). Whenever this skill is invoked, **every single core pillar is MANDATORY — never skip one or treat it as optional**:
- **Continuous character motion & acting (CPU-friendly, no GPU needed):** Whenever a scene shows a person acting, walking, running, jumping, typing, holding an object, or showing emotion, use the **VRM + CMU mocap + normal-pass relighting pipeline** (`bvh2vrm.py` → `render_characters.py` → `painter.person(..., shadow=True)`). Never replace actors with stick figures, flat 2D cartoons, or bouncing cutout PNGs that look broken or disconnected. Use `clip2`+`blend` for smooth pose transitions and eye saccades/breathing for living close-ups.
- **Complete audio & Netflix-grade soundscape:** Always run `voice.py` (Kokoro + Praat + `—` internal pauses + de-esser) + `orchestra.py` (VSCO 2 with a recurring `motif` leitmotif + auto-swells) + `sfx.py` (tactile Foley, subliminal `sub_pressure`, J-cut sound pull-forward, and weaponized silence) + `mix.py` (-14 LUFS, 10-15 LU ducking).
- **Cinema optics & chiaroscuro lighting (even in 2D/stylized worlds):** Every shot goes through `painter.finish()` with **35mm film halation**, **subtle anamorphic chromatic edge fringe**, **3-plane depth (`parallax_fg` + subject + atmospheric `fog`/`motes`)**, **motivated chiaroscuro lighting (`sweep_light`, hard key + deep shadow + rim)**, deliberate camera moves (`cam_move`, `roll` Dutch tilt), and purposeful transitions (`whip_pan`, `wipe_pillar`, `wireframe_dissolve`, `flash_cut`, hard cuts on hits). This makes even stylized 2D/painted worlds feel tangibly real.
- **Stylized, never generic photoreal CGI:** Unique, painterly, prestige-documentary look (think *Arcane* + *Blue Eye Samurai* + Fincher/Netflix investigative docs).
- **3D World Backend (`mode_3d`) is the ONLY user-optional switch:** Default is the CPU-friendly `painter.py` + VRM pipeline (works on any machine without a GPU). Enable **Stylized 3D World Mode** (`references/stylized-3d-optional.md`, `"mode_3d": true`) only when the user asks for 3D environments.

## Before starting: read the request back
1. Copy the user's requirements into a list, in their own words. Keep it beside the plan.
2. Mark each one: where in the film it is met, and how it will be checked.
3. If the user asked to see the plan first, show it and stop.
4. Change only what was asked. Approved picture, voice or trailer stays untouched.
5. After the render, go through the same list again, line by line.

## Be each person on the crew
Do one pass per role, in this order. In each pass decide only that person's things, and write them in the plan.

| Role | Asks | Read |
|---|---|---|
| Director | What must the viewer feel and learn here? What do I hide until later? | `references/directing.md` |
| Screenwriter | Can a person who knows nothing about the subject follow this? Is it sourced? | `references/directing.md` |
| Cameraman, lighting | Where do I stand, why do I move, where is the one light? | `references/camera-light.md` |
| Character designer, animator | What does this person want, and what does the body do before the action? | `references/characters.md` |
| World artist | What moves in this place even when nobody is there? | `references/worlds.md` (and `references/stylized-3d-optional.md` only if user asks for 3D) |
| Voice director | How would a reporter who saw this say it? | `references/sound.md` |
| Composer, sound designer, mixer | What does the scene feel, and when should I be silent? | `references/sound.md` |
| Typographer | Which one word deserves to stand in this place? | `references/typography.md` |
| Editor, checker | Does each shot bring something new? Does it match the request? | `references/checking.md` |

For a new film read all of them. For a fix, read only the matching one.

## One emotion drives everything
Each scene has ONE emotion from `assets/emotions.json` (wonder, curiosity, calm, tender, sadness, suspense, dread, investigation, announcement, thrill, confrontation, shock, hope, triumph, question). The same row sets the voice (deep, high, slow, strong, pauses), the music (chords, instruments, loudness), the light, the camera, the cutting speed and the lettering. So they cannot disagree. A deliberate clash, such as a calm voice over a disaster, needs its reason in `contrast`.

## Sound balance, in one table
| Moment | Music |
|---|---|
| He speaks | 10-15 LU below the voice. Never above it |
| He pauses or the shot has no narration | rises, may be loud |
| The most important words | thins out or stops |
| The biggest event | a moment of silence, then it returns |

## Chapter or trailer
| | Chapter | Trailer |
|---|---|---|
| Job | explain one question fully | make people want the film |
| Average shot | 3-6 s, some 8-10 s | 1-2 s, faster towards the end |
| Must have | evidence, a rest, a turning point, a silence, a hook to the next chapter | a slow start, a build, one title |
| Every few seconds | something new: a fact, a move, a sound, a light. Not always a cut | a new picture |

Never cut a chapter like a trailer.

## Making it
0. First time on a machine: `references/setup.md`.
1. Plan, then Gate 1.
2. Voice: `python3 scripts/voice.py plan.json MODEL_DIR out`. If a line does not fit, cut words. Never speed him up.
3. Music: `ORCHESTRA_BANK=bank.pkl python3 scripts/orchestra.py plan.json out/music.wav`.
4. Sound effects into `out/sfx.wav`, same length, 48 kHz stereo (use `scripts/sfx.py`).
5. Mix: `python3 scripts/mix.py out`.
6. Actors: `python3 scripts/render_characters.py SITE shots.json chars`.
7. Painting: write one function per scene with `scripts/painter.py`.
8. Look at 1 still per scene BEFORE the full render. Fix. Then render once.
9. Join picture and `out/mix.wav`, then Gate 2.

New scene type or new look: make a 15-30 s test first and let the user judge it.

## Format
1920x1080, 24 fps, picture 1920x804 with black bars, H.264 CRF 18-20 yuv420p, AAC 256k 48 kHz, -14 LUFS, peak at or below -1 dB.

## When reporting
Short and plain. Say what was checked by looking, what only by measuring, and what is still weak. The checker measures loudness and words; it cannot judge whether music is moving, so say that the user's ears decide. Send one file at a time.
