# Catalogue

Written by `selftest.py --ear --catalog`. Do not edit by hand.

**Ear** is how strongly an independent classifier, trained on real recordings and not told what it was hearing, recognised the sound (average of 3 takes). *clear* 0.35 or more, *partly* 0.15 to 0.35, *unsure* below that: very short or simply not recognised, so let the user judge those with extra care. *invented* sounds exist in no recording of nature, so there is nothing to recognise. Real recordings themselves often land between 0.3 and 0.9.

Every sound also takes: `space` where it happens: booth, desk, room, studio, bathroom, corridor, garage, warehouse, hall, church, cinema, cave, metal, outdoor, street, forest, canyon, field, open, plate, spring, none; `distance` metres from the microphone; more distance = more room, less detail; `wet` trim of the room sound in dB (-6 drier, +6 wetter); `pitch` semitones up or down, like changing tape speed (also changes size and length); `tone` tilt in dB: + brighter, - darker; `grit` 0 clean .. 1 heavy analogue saturation; `width` 0 mono .. 1 as made .. 1.5 wider; `backwards` 1 plays it in reverse.

## motion

**whoosh** Air pushed aside by something moving: transitions, slides, camera moves, punches that miss. · ear: clear (0.36)  
`dur=0.7` seconds; `size=0.45` 0 small and bright .. 1 huge and dark; `style=air` what moves: air, cloth, stick, blade, deep, energy; `bright=0.5` 0 muffled .. 1 airy top; `weight=0.35` low-end push 0..1; `pan=0.6` travel: 0 none, 1 full left to right, -1 right to left; `peak=0.42` where the loudest moment falls, 0..1 of the length · `space=studio` `distance=0.9`

**swish** Light quick swipe for interface elements, cards and text sliding in. · ear: partly (0.24)  
`dur=0.32` seconds; `soft=0.45` 0 crisp .. 1 very soft; `pan=0.35` travel -1..1 · `space=desk` `distance=0.5`

**flyby** Something flies past your head, with real Doppler shift and travel. · ear: partly (0.23)  
`dur=2.4` seconds; `what=ship` what passes: air, arrow, ship, jet, bullet; `speed=45.0` metres per second (12 thrown object, 40 arrow, 90 jet); `near=4.0` closest distance in metres; `side=1` 1 left to right, -1 right to left · `space=open` `distance=0.6`

**riser** Tension that climbs and stops dead on the hit. The last sample is the peak: align the END with your cut. · ear: invented  
`dur=3.0` seconds; `style=cinematic` cinematic (everything); air; strings; metal; engine; `climb=1.0` octaves the pitch rises; `pulse=0.35` 0 smooth .. 1 throbbing faster and faster; `dark=0.35` 0 bright .. 1 dark; `tail=0.0` seconds of echo left after the stop (0 = clean cut) · `space=none` `distance=0.8`

**downer** Energy draining away: power-downs, closing transitions, endings. · ear: invented  
`dur=2.2` seconds; `fall=2.0` octaves the pitch drops; `dark=0.5` 0 bright .. 1 dark · `space=hall` `distance=6.0`

**suck** Reverse swell that is sucked into a cut: the breath before an impact. · ear: invented  
`dur=1.2` seconds; `metal=0.5` 0 pure air .. 1 reversed cymbal · `space=none` `distance=0.8`

## hits

**impact** Cinematic hit: logo reveals, titles slamming in, big cuts. · ear: invented  
`weight=0.6` low end 0..1; `made_of=drum` what gets hit: drum, metal, wood, stone, glass; `hard=0.55` 0 soft and round .. 1 violent; `debris=0.25` bits flying off 0..1; `place=cinema` the place that answers: hall, cinema, warehouse, church, canyon, room...; `tail=0.0` amount of room in dB · `space=none` `distance=0.8`

**boom** Deep distant boom with a long low tail. · ear: clear (0.56)  
`dur=3.5` seconds of tail; `depth=0.6` 0 thump .. 1 floor-shaking; `far=0.5` 0 next door .. 1 on the horizon · `space=none` `distance=0.8`

**explosion** Blast, fireball and falling debris. · ear: clear (0.53)  
`size=0.5` 0 grenade .. 1 building; `far=0.15` 0 in your face .. 1 far away; `debris=0.5` rubble raining down 0..1; `dur=4.0` seconds · `space=none` `distance=0.8`

**punch** Body hit: fights, comic slams, text that lands with force. · ear: unsure (0.12)  
`power=0.6` 0 jab .. 1 knockout; `bone=0.25` crack on top 0..1; `swing=0.3` air before the hit 0..1 · `space=studio` `distance=0.8`

**braam** The trailer horn: a wall of low brass. · ear: invented  
`note=46.2` root in Hz (41 = low E, 55 = A); `dur=3.6` seconds; `anger=0.6` 0 noble .. 1 distorted; `fall=0.5` semitones it sags at the end · `space=none` `distance=0.8`

**sub_drop** Pure low-end drop that you feel more than hear. · ear: invented  
`dur=2.2` seconds; `start=110.0` Hz at the start; `end=30.0` Hz at the end · `space=none` `distance=0.8`

## interface

**click** A real button: it goes down AND comes back up. · ear: unsure (0.10)  
`kind=mouse` mouse, button, pen, switch, soft; `hold=0.05` seconds between press and release (0 = press only); `force=0.9` 0.3 gentle .. 1 firm · `space=desk` `distance=0.22`

**tick** Tiny dry tick for hovers, counters, sliders and list items. · ear: unsure (0.09)  
`material=plastic` plastic, wood, glass, steel, bone, stone...; `pitch_hz=1500.0` size of the little object in Hz · `space=desk` `distance=0.22`

**typing** Someone typing, with words, pauses and a human rhythm. Every key is different. · ear: clear (0.98)  
`dur=2.5` seconds; `speed=90.0` words per minute; `board=laptop` laptop, mechanical, office, typewriter; `end=0` 1 finishes with a firm Enter · `space=desk` `distance=0.17`

**pop** Round little pop for things that appear. · ear: clear (0.86)  
`kind=mouth` mouth, bubble, cork, soft; `size=0.45` 0 tiny .. 1 fat · `space=desk` `distance=0.22`

**toggle** Switch flipping on or off: light switches, toggles, latches. · ear: unsure (0.11)  
`on=1` 1 on (rises) or 0 off (falls); `big=0.3` 0 small toggle .. 1 industrial breaker · `space=room` `distance=0.5`

**notify** Notifications, confirmations, errors, rewards: played on small physical instruments. · ear: invented  
`mood=message` message, success, done, error, warning, single, open, close, coin, levelup, question; `instrument=marimba` marimba, glass, bell, kalimba, vibraphone, wood, chime, harp, celesta; `key_hz=587.3` the home note in Hz (523 = C5); `speed=1.0` 1 normal, 2 twice as fast · `space=plate` `distance=1.0`

## objects

**knock** Knuckles or an object on a surface: doors, desks, walls. · ear: clear (0.58)  
`on=wood` wood, hardwood, metal, glass, ceramic, plastic, stone, cardboard; `times=3` how many knocks; `every=0.17` seconds between them; `size=0.5` 0 small thing .. 1 big panel · `space=room` `distance=0.4`

**drop** Something falls, bounces and settles. · ear: partly (0.22)  
`what=metal` wood, hardwood, metal, glass, ceramic, plastic, stone, cardboard; `size=0.4` 0 small .. 1 big; `bounces=5` how many; `bounce=0.5` 0 dead .. 1 lively · `space=room` `distance=0.45`

**clang** Metal struck hard: pipes, anvils, tools, sheets. · ear: clear (0.61)  
`kind=pipe` pipe, anvil, sheet, pan, chain_link; `size=0.5` 0 small, high .. 1 big, low; `ring_out=0.6` 0 damped .. 1 rings freely · `space=studio` `distance=0.9`

**clink** Glasses, cups and bottles touching. · ear: clear (0.43)  
`what=glass` glass, crystal, ceramic; `size=0.45` 0 small .. 1 big; `times=1` how many touches · `space=room` `distance=0.35`

**glass_break** Glass shattering and its pieces raining down. · ear: clear (0.77)  
`size=0.5` 0 a small glass .. 0.5 a bottle .. 1 a shop window; `scatter=0.5` how long pieces keep falling 0..1 · `space=room` `distance=0.6`

**wood_crack** Wood snapping: branches, planks, crates. · ear: clear (0.42)  
`size=0.45` 0 twig .. 1 beam; `splinters=0.5` 0 clean snap .. 1 long tearing · `space=studio` `distance=1.0`

**coins** Coins dropped, tossed or counted. · ear: clear (0.36)  
`count=4` how many coins; `spin=1` 1 lets the last one spin and settle · `space=desk` `distance=0.28`

**keys** A bunch of keys shaken, picked up or dropped. · ear: clear (0.39)  
`dur=1.1` seconds; `energy=0.5` 0 gentle .. 1 shaken · `space=desk` `distance=0.28`

**paper** Paper: a page turned, a sheet crumpled, torn or slid. · ear: unsure (0.09)  
`action=page` page, crumple, tear, slide; `dur=0.8` seconds; `stiff=0.45` 0 tissue .. 1 card · `space=desk` `distance=0.35`

**door** Doors: open, close or slam. · ear: partly (0.19)  
`action=close` open, close, slam; `made_of=wood` wood, metal; `size=0.5` 0 cupboard .. 1 gate; `dur=0.9` seconds of movement · `space=room` `distance=0.5`

**sword** Blades: drawn, swung, or clashing. · ear: clear (0.53)  
`action=clash` clash, draw, swing; `size=0.5` 0 dagger .. 1 greatsword; `ring_out=0.6` 0 dull .. 1 singing steel · `space=studio` `distance=1.0`

**slap** Flat hit: a slap, a book on a table, a clap. · ear: clear (0.43)  
`what=hand` hand, book, clap; `force=0.8` 0..1 · `space=room` `distance=0.35`

**spring** Cartoon or mechanical boing. · ear: partly (0.21)  
`size=0.45` 0 tiny .. 1 mattress; `wobble=0.6` 0..1 · `space=desk` `distance=0.5`

**crunch** Bites, dry leaves, snacks, gravel under a tyre. · ear: unsure (0.11)  
`dur=0.35` seconds; `size=0.4` 0 crisps .. 1 ice and bones; `wet_=0.0` juiciness 0..1 · `space=desk` `distance=0.3`

## steps

**footsteps** Walking or running: every step is different, left and right feet too. · ear: partly (0.30)  
`ground=wood` wood, stone, tile, metal, gravel, dirt, grass, leaves, snow, mud, water, carpet; `steps=6` how many; `pace=0.55` seconds between steps (walk 0.55, run 0.30); `shoe=boot` sneaker, boot, heel, barefoot; `weight=0.5` 0 light .. 1 heavy · `space=room` `distance=0.25`

## nature

**splash** Something hits water and the spray falls back. · ear: partly (0.33)  
`size=0.5` 0 a pebble .. 0.5 an open hand or a ball .. 1 a person jumping in; `depth=0.45` how much it plunges: 0 flat slap .. 1 deep gulp of air; `spray=0.6` amount of drops thrown up; `calm=1.2` seconds the water takes to settle · `space=outdoor` `distance=0.45`

**drip** Drops falling into water, one by one. · ear: partly (0.21)  
`drops=5` how many; `every=0.75` seconds between drops; `size=0.45` 0 tiny, high .. 1 fat, low; `dur=0.0` length in seconds (0 = just the drops) · `space=cave` `distance=1.6`

**rain** (loop) Steady rain. Loops seamlessly. · ear: clear (0.92)  
`dur=12.0` loop length in seconds; `intensity=0.5` 0 drizzle .. 0.5 rain .. 1 downpour; `surface=ground` what it falls on: ground, puddles, leaves, window, metal, umbrella; `close=0.5` 0 heard from afar .. 1 drops right in front of you · `space=open` `distance=0.5`

**thunder** Lightning strikes: a tearing crack up close, a long rolling rumble from afar. · ear: clear (0.76)  
`km=0.9` distance to the lightning in kilometres (0.15 overhead .. 5 far); `dur=7.0` seconds of rolling; `rumble=0.6` weight of the lows 0..1 · `space=forest` `distance=1.0`

**wind** (loop) Wind, from a breeze to a howling gale. Loops. · ear: clear (0.47)  
`dur=14.0` loop length in seconds; `strength=0.5` 0 breeze .. 1 storm; `gusts=0.5` how irregular 0..1; `howl=0.45` whistling through gaps 0..1; `leaves=0.0` trees and dry leaves 0..1 · `space=none` `distance=0.8`

**fire** (loop) Burning wood: from a candle-size flicker to a roaring blaze. Loops. · ear: clear (0.42)  
`dur=12.0` loop length in seconds; `size=0.4` 0 small campfire .. 1 blaze; `crackles=0.6` amount of snapping 0..1 · `space=open` `distance=0.4`

**stream** (loop) Running water: a trickle, a brook or a river. Loops. · ear: clear (0.63)  
`dur=12.0` loop length in seconds; `flow=0.4` 0 trickle .. 0.5 brook .. 1 river rapids · `space=open` `distance=0.5`

**waves** (loop) Sea waves rolling in, breaking and draining off the shore. Loops. · ear: clear (0.74)  
`dur=24.0` loop length in seconds; `size=0.5` 0 lapping .. 1 heavy surf; `every=7.5` seconds between waves; `pebbles=0.25` stones rattling in the backwash 0..1 · `space=open` `distance=0.4`

**pour** Liquid filling a glass, a cup or a bucket. · ear: clear (0.47)  
`dur=2.6` seconds of pouring; `vessel=0.3` 0 small glass .. 1 bucket; `flow=0.5` 0 thin stream .. 1 gush · `space=desk` `distance=0.3`

**bubbling** (loop) Bubbles rising under water, a potion, boiling or a diver. Loops. · ear: partly (0.31)  
`dur=8.0` loop length in seconds; `size=0.5` 0 fizz .. 1 big slow bubbles; `density=0.5` 0 a few .. 1 rolling boil; `thick=0.0` 0 water .. 1 mud, lava, slime · `space=none` `distance=0.8`

**birds** (loop) Birdsong around you. Loops. · ear: clear (0.78)  
`dur=16.0` loop length in seconds; `density=0.45` 0 one shy bird .. 1 dawn chorus; `air=0.3` soft outdoor background 0..1 · `space=forest` `distance=1.0`

**crickets** (loop) Summer night: crickets near and far. Loops. · ear: clear (0.50)  
`dur=12.0` loop length in seconds; `density=0.5` 0 a lone cricket .. 1 a whole field; `warmth=0.5` night temperature 0..1 (warmer = faster) · `space=open` `distance=0.5`

## machines

**camera** Camera shutter: mirror, curtain, and the little motor. · ear: partly (0.15)  
`shots=1` how many; `motor=0.5` film or mirror motor 0..1 · `space=desk` `distance=0.25`

**clock** (loop) Clock ticking. Loops at a whole number of ticks. · ear: clear (0.39)  
`dur=8.0` loop length in seconds; `every=1.0` seconds per tick; `big=0.5` 0 watch .. 1 grandfather clock · `space=room` `distance=0.3`

**engine** (loop) Combustion engine idling or revving. Loops when dur is long. · ear: clear (0.64)  
`dur=6.0` loop length in seconds; `rpm=1100.0` 900 idle .. 6000; `cylinders=2` 1 moped, 2 motorbike, 4 car, 8 truck or V8; `rough=0.45` 0 smooth .. 1 rattling; `rev=0.0` 0 steady .. 1 throttle going up and down · `space=open` `distance=0.5`

**electricity** Sparks, arcs and electric hum. · ear: partly (0.20)  
`kind=arc` arc (Tesla coil), spark (one snap), hum (transformer); `dur=1.2` seconds; `power=0.6` 0..1 · `space=studio` `distance=0.7`

**vinyl** (loop) Record surface noise: crackle and warm hiss. Loops under anything. · ear: clear (0.39)  
`dur=8.0` loop length in seconds; `dust=0.4` 0 clean .. 1 flea market · `space=none` `distance=0.8`

**tape_stop** Anything musical grinding to a halt. Also good as a comic fail. · ear: invented  
`dur=0.9` seconds; `up=0` 1 starts up instead of stopping · `space=none` `distance=0.8`

**steam** Gas or air under pressure: valves, brakes, spray cans. · ear: clear (0.85)  
`dur=1.8` seconds; `pressure=0.6` 0 leak .. 1 blast · `space=studio` `distance=0.7`

**alarm** Alarms and sirens, through a real horn in a real place. · ear: clear (1.00)  
`kind=siren` buzzer, siren, bell, beacon; `dur=3.0` seconds · `space=warehouse` `distance=5.0`

## scifi

**laser** Energy weapon shot. · ear: invented  
`size=0.4` 0 pistol .. 1 cannon; `gritty=0.5` 0 clean .. 1 dirty · `space=warehouse` `distance=3.0`

**power_up** Energy building and locking in: charging, activating, starting a machine. · ear: invented  
`dur=1.4` seconds; `down=0` 1 powers down instead; `big=0.5` 0 gadget .. 1 reactor · `space=garage` `distance=1.6`

**forcefield** (loop) Shield, portal or energy barrier humming in place. Loops. · ear: invented  
`dur=6.0` loop length in seconds; `energy=0.4` 0 calm .. 1 unstable; `tone=58.0` base frequency in Hz · `space=garage` `distance=1.0`

**scanner** Scanning, analysing, hologram appearing: glassy movement with data in it. · ear: invented  
`dur=1.6` seconds; `sweeps=2` passes of the beam; `data=0.5` chatter of little blips 0..1 · `space=plate` `distance=1.0`

**glitch** Digital failure: buffers repeating, bits crushed, signal tearing. · ear: invented  
`dur=0.7` seconds; `chaos=0.5` 0 a hiccup .. 1 total breakdown; `body_=0.4` 0 thin and bright .. 1 heavy · `space=none` `distance=0.8`

**teleport** Appearing or vanishing in a fold of space. · ear: invented  
`dur=1.3` seconds; `arrive=1` 1 arriving (ends in a hit) or 0 leaving · `space=hall` `distance=5.0`

**magic** Spells, sparkles, rewards and things that shimmer. · ear: invented  
`kind=sparkle` sparkle, cast, heal, curse; `dur=1.6` seconds; `density=0.5` 0 a few .. 1 a cascade · `space=plate` `distance=1.0`

## ambience

**ambience** (loop) A whole place, layered: the bed plus the small things that happen in it. · ear: clear (0.87)  
`dur=20.0` loop length in seconds; `place=forest_day` room, office, forest_day, forest_night, rainy_window, storm, seaside, city, cave, dungeon, spaceship, factory, underwater, desert, campfire, horror; `life=0.5` how much happens 0..1 · `space=none` `distance=0.8`

**drone** (loop) Dark, evolving tone bed for tension, menus and title screens. Loops. · ear: invented  
`dur=16.0` loop length in seconds; `root=55.0` Hz of the lowest note; `mood=dark` dark, warm, cold; `motion=0.4` 0 still .. 1 restless · `space=cinema` `distance=8.0`
