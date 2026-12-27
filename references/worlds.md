# Worlds and materials

A place is a character. Before drawing, answer: what time, what weather, what sound, what moves by itself?

| Thing | painter.py | Make it live | Material |
|---|---|---|---|
| Sky | `sky` | clouds drift, light behind them | soft, never flat |
| Mountains | `mountains` | near ridge moves faster than far | far = lighter and bluer |
| Water | `water` | reflection stretches, glints | dark at your feet, bright at the horizon |
| Trees | `tree` leaf, bare, pine | crown sways later than trunk | dark mass, light gaps |
| Road | `road` | lines run to the viewer, wet shine | wet at night |
| Vehicles | `car` | lamps, spray, small bounce | edge light, no detail needed |
| Buildings, city | `city` | windows go on and off, beams | glass takes sky colour |
| Corridor | `corridor` | lamps pass, one flickers | concrete, lines to one point |
| Machine, gears | `machine`, `ring`, `metal` | every gear turns with its neighbour | bright scratch, black gap |
| Big door | `door` | opens with weight: slow, then heavy stop | light through the gap first |
| Animals | `beast` horse, wolf, deer; `birds` | walk cycle, head low or alert | silhouette, middle or far distance only |
| Rain, fire | `rain`, `fire` | wind changes, sparks | fire lights the people near it |
| Fog, light rays | `fog`, `shafts` | always slowly moving | hides what we do not need |

See them all: `python3 scripts/painter.py demo sheet.png`.

## Painted finish
Everything goes through `finish()`: brush texture, glow, dark corners, grain, camera shake. Same finish for every shot, or the film falls apart.
Few details, big shapes: light shape on dark, or dark shape on light. Smoke, fire and rain are drawn flat over the 3D people; that mix is the look.

## Sound belongs to the place
Water has a low wash, city a far hum, corridor an echo, forest wind and one bird. Put it in the `sfx` of the plan.

## New place
Draw one still, look at it at full size, compare with real photographs of that place. Ask: would someone recognise it in one second without a caption? If not, change the outline first, details last.
