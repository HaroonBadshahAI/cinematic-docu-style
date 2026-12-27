# Voice, music, effects, balance

## Voice
Emotion is in the melody of the sentence even more than in how high it is. Direct each line; do not read them all the same.
| Feeling | Height | Speed | Shape |
|---|---|---|---|
| Suspense | low | slow | flat, falls at the end, pause before the key word |
| Dread | lowest | slowest | almost a whisper, long gaps |
| Sadness | low, soft | slow | falling |
| Announcement | middle, strong | steady | clear stress on the fact |
| Thrill | higher | faster | short lines, no gaps |
| Confrontation | deep, strong | steady | hard stops |
| Question | rises a little | slow | then silence |
| Hope | a little higher | easy | opens at the end |

`voice.py` does this from the scene's emotion. Small steps: more than 2 semitones sounds fake. Same speaker for the whole film.

## Music
- It plays the **feeling**, sound effects play the **event**. Never both doing the same thing.
- It changes when meaning, place or action changes. One change at the right second beats five.
- Its speed agrees with the cutting. Hits land on cuts, within 2 frames.
- One short theme (4-6 notes) for the film; it returns slower, lower or broken as the story turns.
- Investigation is pulse, low strings, single piano notes, held tension. Not sweet, sad, fairy-tale orchestra.
- Fear: low drone, trembling strings, high thin notes, notes that do not resolve, heartbeat, layers added one by one, sudden stop.
- Haunting: one lonely high voice or bowed metal with much echo over a low note.
- Never a random synth bed. If a layer cannot be explained by the scene, remove it.

## Effects
Each scene: one background of the place, one or two actions (step, key, cloth, door), one accent at most. Rise into a cut 0.6-1.5 s, boom on it. An effect must not cover a word.

## Balance
- While he speaks, music is 10-15 LU under him. `mix.py` enforces it, `verify.py` measures it line by line.
- Background sounds 15-20 under him.
- In pauses music rises within 0.3-0.5 s and falls 0.2-0.3 s before he speaks again.
- "I cannot hear the music" on a phone means there is too little between 200 and 2000 Hz. Add middle instruments, not bass and not volume.
- Whole film -14 LUFS, peak at most -1 dB.

## Silence
Plan at least one: 0.5-1.5 s of almost nothing before the biggest fact.
