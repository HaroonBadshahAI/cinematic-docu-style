# Characters: design, movement, face

The viewer judges the film by its people first.

## Design
- One readable outline each: test it as a black shape. Hair, coat, shoulders and posture must tell people apart.
- Two or three colours. The hero carries one small accent nobody else has.
- Clothes fit time and job. No robes or costumes that belong to another story.
- Same model, same clothes, same accent in every chapter. Keep a cast list.
- No stick figures, flat puppets, or floating accessories.

## Acting before moving
Write the motive first ("he wants to finish before someone comes"). Then the order of the body: **eyes, head, chest, arms, hands**. The body follows about 2-4 frames behind each other.

## The rules of movement
| Rule | In practice |
|---|---|
| Get ready first | dip before a jump, pull back before a punch: 4-8 frames |
| Weight | hips lead, feet stay planted, landing bends the knees |
| Curves | hands and head travel in arcs, not straight lines |
| Follow through | hair, coat and arms arrive later than the body |
| Nothing stops at once | the last part settles 6-10 frames later |
| Small second action | breath, a finger tapping, a glance |
| Never dead | even still, he breathes, blinks, shifts weight |

Walking is about one step per 12 frames, running about one per 8.

## Real recorded motion
`scripts/bvh2vrm.py` turns a recorded human movement (BVH) into motion for a VRM actor. All of these were put on an actor and looked at:

| Move | Clip | Direct it like this |
|---|---|---|
| Walk | 02_01 | camera beside him, feet visible at least once |
| Run | 09_01 | side view, soft dark things passing the lens |
| Jump | 16_01 | show the bend, cut on the highest point |
| Punch | 02_05 | see the punch box below |
| Fight | 14_01 | two actors face each other, 1.1-1.3 m apart, different start seconds |
| Kick | 74_03 | low camera |
| Duck, avoid | 77_09 | something passes over him |
| Sneak | 77_29 | backlight, long shadow |
| Pick up, grab | 69_73 | cut to the hand at contact |
| Climb | 13_33 | look up from below |
| Sleep, lie down, get up | 140_01 | speed 0.02, `breathe`, eyelids `lid:0` |
| Yawn, stretch, small life | 56_07 | quiet scene |
| Sit and type | built in: `act:"type"` | hands and face in two shots |
| Stand, sit | built in: `act:"stand"`, `"sit"` | add `look` and `face` |

Also in the same collection, not tested here: 14_07 reach, 13_09 drink, 13_01 sit and stand, 17_03 quiet walk, 02_07 sword, 56_02 smash, 22_12 stumble. Test a new clip on a contact sheet before using it.

**Punch:** body turns first, bent arm follows, arm snaps straight 1-2 frames before contact, camera shake (`quake`) and boom on contact, 2 frames held, then the reaction of the one who is hit. The reaction sells it. Cut between the swing and the reaction; bodies do not really touch.
**Grab:** eyes find it, arm goes, 2 frames of stillness, fingers close (`fist` 0.2 to 0.9), the object moves with the hand.
**Typing:** fingers never in the same rhythm; burst, stop, read, one hard key.

## Face
`face:{smile,worry,anger,surprise,mouth,lid}` from 0 to 1. Change over 6-12 frames, never in one. Eyes move before the head. Real feeling is small: 0.3-0.6. Keep 1.0 for one shot in the film.
Narration is off screen, so do not move mouths to it.

## Running it
SITE needs `assets/characters.html`, `assets/characters.js`, `node_modules`, the `.vrm` files, and `mo/<clip>.json`. The header of `scripts/render_characters.py` shows the shot file. `{"k":[a,b]}` moves any number during the shot. `on:"head"` or `"hips"` makes the camera follow. Give a model's own `yaw` if it faces away.
In the painting: `person(im,"run",i,scale,dx,dy,...)`; `flat=` makes a silhouette.

## Honest limits
Faces are anime style with simple expressions. Cloth and hair barely react. Hands do not truly hold objects: hide the contact with the angle or a cut. Long full-lit full-body shots show the weakness; use light, fog, framing and shorter shots.
