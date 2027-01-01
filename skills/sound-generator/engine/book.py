"""Descriptions that were generated, listened to by the two networks and kept. Use one by name, or adapt the sentence.
one: keep a single hit. loop: a background that repeats. es: Spanish words to search by."""


def _e(seconds, say, es, one=False, loop=False):
    return {'say': say, 'seconds': seconds, 'es': es, 'one': one, 'loop': loop}


EFFECTS = {
    # water
    'splash-big': _e(4, 'A person jumps into a lake, one deep heavy water splash, spray and droplets falling back on the surface, close stereo recording outdoors', 'agua salpicando chapuzon caer al agua'),
    'splash-small': _e(3, 'A stone drops into calm water, one short plop with a small splash and a few droplets, close microphone', 'agua piedra salpicar'),
    'water-pour': _e(5, 'Water poured from a bottle into a glass, filling up, gurgling, close recording in a quiet kitchen', 'agua servir verter vaso'),
    'water-drip': _e(8, 'Single water drops falling into a pool inside a cave, long natural echo, quiet', 'agua gotas goteo cueva', loop=True),
    'swim': _e(6, 'Someone swimming front crawl in a pool, arms splashing rhythmically, close recording', 'agua nadar'),
    'bubbles': _e(5, 'Underwater bubbles rising, muffled gurgling, hydrophone recording', 'agua burbujas'),
    'rain': _e(10, 'Steady heavy rain falling on leaves and ground, no thunder, wide stereo field recording', 'agua lluvia', loop=True),
    'river': _e(10, 'Small river flowing over rocks, gentle babbling water, nature recording', 'agua rio arroyo', loop=True),
    'waves': _e(12, 'Ocean waves breaking on a sandy beach and pulling back, calm, stereo field recording', 'agua olas mar playa', loop=True),
    'underwater': _e(10, 'Deep underwater ambience, muffled low rumble, slow bubbles, calm and dark', 'agua bajo el mar submarino', loop=True),
    # weather and nature
    'thunder': _e(8, 'One loud thunder crack followed by a long deep rolling rumble, distant rain, outdoor field recording', 'trueno tormenta'),
    'wind': _e(10, 'Strong wind howling through mountains, gusts rising and falling, field recording', 'viento', loop=True),
    'fire': _e(10, 'Campfire burning, wood crackling and popping, close microphone, quiet night', 'fuego fogata hoguera', loop=True),
    'birds': _e(10, 'Birdsong at dawn in a calm forest, field recording', 'pajaros aves bosque', loop=True),
    'night': _e(10, 'Crickets and insects at night in the countryside, calm, field recording', 'grillos noche', loop=True),
    # hits and breaks
    'explosion': _e(5, 'One massive explosion, sharp blast, deep bass rumble and debris raining down, long tail fading out, cinematic', 'explosion bomba'),
    'explosion-far': _e(6, 'A distant explosion echoing over a valley, deep muffled boom with a long rolling tail', 'explosion lejos'),
    'hit-cinematic': _e(4, 'One deep cinematic impact hit, hard transient, huge low boom and a long dark reverb tail, movie trailer sound design', 'golpe impacto cine logo'),
    'punch': _e(2, 'One hard punch to the body, meaty thud with a short cloth rustle, dry close recording, film foley', 'puñetazo golpe pelea', one=True),
    'body-fall': _e(2, 'A person falls on a wooden floor, heavy body thud, cloth movement, dry foley recording', 'caida cuerpo'),
    'rocks': _e(4, 'Large rocks tumbling and crashing down a cliff, heavy stones and gravel, close recording', 'rocas piedras derrumbe'),
    'glass-break': _e(3, 'A glass bottle smashes on a concrete floor, sharp crash, small shards tinkling and settling, dry close recording', 'cristal vidrio romper'),
    'wood-crack': _e(2, 'A thick dry wooden branch snaps in two, sharp crack and splinters, close recording', 'madera romper rama', one=True),
    'metal-clang': _e(3, 'A heavy steel pipe hits a concrete floor once, loud metallic clang ringing out, large empty warehouse', 'metal golpe'),
    'chop-tree': _e(2, 'An axe chops into a tree trunk once, hard wooden thunk, outdoors, close recording', 'hacha talar arbol madera', one=True),
    'pickaxe': _e(2, 'A pickaxe strikes rock once, sharp metallic chink with small stones falling, close recording', 'pico minar piedra', one=True),
    'dig': _e(2, 'A shovel digs into dirt once, gritty scrape and soft earth thrown, close recording', 'pala cavar tierra', one=True),
    'block-place': _e(2, 'A heavy stone block is set down on stone once, short solid thud, close dry recording', 'bloque colocar construir', one=True),
    # fight
    'sword-clash': _e(2, 'Two steel swords clash once, bright metallic ring with fast decay, close recording, film foley', 'espada choque', one=True),
    'sword-swing': _e(2, 'One fast sword swing through the air, sharp airy whoosh, no impact, dry close recording', 'espada corte aire'),
    'sword-draw': _e(2, 'A steel sword drawn from a leather scabbard, long metallic scrape and ring, close recording', 'espada desenvainar'),
    'arrow': _e(2, 'A bow releases an arrow, string twang, fast whistle of air and a thud into a wooden target', 'flecha arco'),
    'anvil': _e(3, 'A blacksmith hammer strikes an anvil once, bright ringing metal, workshop', 'yunque herrero forja', one=True),
    'gun-shot': _e(3, 'One pistol shot outdoors, sharp loud crack with a short natural echo', 'disparo pistola', one=True),
    'reload': _e(3, 'Reloading a rifle, magazine click and metal bolt sliding, close dry recording', 'recargar arma'),
    # objects
    'door-close': _e(3, 'A heavy wooden door slams shut once, low thump and the metal latch clicking, quiet stone hallway', 'puerta cerrar', one=True),
    'door-creak': _e(4, 'An old wooden door creaks open slowly, rusty hinges squeaking, empty house', 'puerta chirriar abrir'),
    'door-scifi': _e(3, 'A science fiction spaceship door slides open, pneumatic hiss and a smooth heavy mechanical slide, ends with a soft clunk', 'puerta futurista nave'),
    'chest-open': _e(3, 'An old wooden treasure chest opens, metal latch click, wood creak, close recording', 'cofre tesoro abrir'),
    'keys': _e(3, 'A bunch of metal keys jingling in a hand, close dry recording', 'llaves'),
    'coins': _e(3, 'A handful of metal coins dropped on a wooden table, bright clinking and spinning to a stop', 'monedas caer'),
    'paper': _e(3, 'A sheet of paper crumpled into a ball by hand, crisp crackling, close dry recording', 'papel arrugar'),
    'page-turn': _e(2, 'One page of an old book turned slowly, soft paper rustle, close quiet recording', 'pagina libro', one=True),
    'zipper': _e(2, 'A jacket zipper pulled up quickly, close dry recording', 'cremallera cierre'),
    'switch': _e(1, 'A light switch flipped once, short plastic click, close dry recording', 'interruptor luz', one=True),
    'lever': _e(3, 'A heavy rusty metal lever pulled down, mechanical clunk and ratchet, close recording', 'palanca'),
    'typing': _e(5, 'Typing fast on a mechanical computer keyboard, close dry recording, quiet room', 'teclado escribir'),
    'camera': _e(1, 'One camera shutter click, mechanical SLR, close dry recording', 'camara foto', one=True),
    'clock': _e(8, 'A wall clock ticking steadily, close recording in a silent room', 'reloj tictac', loop=True),
    'match': _e(3, 'A match struck and lit, scratch and flare of flame, close recording', 'cerilla fosforo'),
    'eat': _e(2, 'One bite into a crisp apple, crunchy and juicy, close recording', 'comer morder manzana', one=True),
    'cash-register': _e(2, 'An old cash register opens, bell ring and the drawer sliding out, ka-ching', 'caja registradora dinero comprar'),
    'party-popper': _e(2, 'A party popper goes off, sharp pop and paper confetti fluttering down, close recording', 'confeti fiesta'),
    'firework': _e(5, 'One firework rocket whistles up and explodes with a crackling burst, outdoors at night', 'fuegos artificiales cohete'),
    # footsteps
    'steps-gravel': _e(5, 'Slow footsteps walking on loose gravel, crunching stones, close microphone near the ground', 'pasos grava caminar'),
    'steps-wood': _e(5, 'Footsteps of boots walking on a wooden floor, steady pace, indoor room', 'pasos madera caminar'),
    'steps-grass': _e(5, 'Footsteps walking through dry grass and leaves, soft rustling, close recording', 'pasos hierba cesped caminar'),
    'steps-snow': _e(5, 'Footsteps walking on fresh snow, soft squeaky crunch, close recording', 'pasos nieve caminar'),
    'steps-run': _e(4, 'A person running on concrete in sneakers, fast steady footsteps, close recording', 'pasos correr'),
    # creatures
    'monster-roar': _e(4, 'A huge monster roars once, deep guttural growl with a raspy tail, cinematic creature sound design', 'monstruo rugido'),
    'zombie': _e(4, 'A zombie groaning and gurgling slowly, raspy breath, close recording, horror game', 'zombi'),
    'dog': _e(2, 'A large dog barks twice, deep and loud, outdoors, close recording', 'perro ladrido'),
    'cat': _e(2, 'A cat meows once, close recording in a quiet room', 'gato maullido'),
    'horse': _e(6, 'A horse galloping on dirt, steady hooves, close recording', 'caballo galope'),
    'wolf': _e(6, 'A lone wolf howls in the distance at night, natural echo', 'lobo aullido'),
    'wings': _e(3, 'A large bird flaps its wings and takes off, heavy feather whooshes, close recording', 'alas volar'),
    'slime': _e(2, 'Wet slime squelch, sticky gooey squish, one short movement, close recording', 'baba pegajoso'),
    'heartbeat': _e(8, 'A slow deep heartbeat, low double thump, tense and close', 'corazon latido', loop=True),
    # machines
    'engine-start': _e(5, 'A car engine starts and idles, ignition and low rumble, close recording', 'motor coche arrancar'),
    'car-pass': _e(5, 'A fast car passes by from left to right on a road, doppler effect, stereo recording', 'coche pasar'),
    'helicopter': _e(10, 'A helicopter hovering overhead, chopping rotor blades, outdoor recording', 'helicoptero', loop=True),
    'robot-arm': _e(3, 'A robotic arm moves and stops, electric servo motor whirring, precise mechanical movement, close recording', 'robot motor'),
    'machine': _e(10, 'Industrial machine running, rhythmic metal stamping and motor hum, inside a factory', 'maquina fabrica', loop=True),
    'alarm': _e(6, 'An emergency alarm siren wailing in a large building, loud, echoing', 'alarma sirena'),
    'electric': _e(2, 'A short electric arc zaps and crackles, high voltage spark, close recording', 'chispa electricidad'),
    # science fiction and magic
    'laser': _e(2, 'A science fiction laser gun fires one shot, punchy electric zap with a short metallic tail, game sound effect', 'laser disparo', one=True),
    'shield': _e(4, 'Force field turns on, humming electric energy rising and holding, science fiction sound design', 'escudo energia'),
    'teleport': _e(3, 'Science fiction teleport, quick rising energy swirl that bursts and vanishes with sparkles, game sound effect', 'teletransporte'),
    'portal': _e(10, 'Magic portal open, deep throbbing drone, ethereal wind swirling', 'portal', loop=True),
    'spell': _e(4, 'Magic spell, shimmering chimes swirl and burst into sparkles, fantasy video game', 'magia hechizo'),
    'fireball': _e(3, 'A fireball is thrown, flame ignition whoosh flying past and a fiery burst, fantasy game sound effect', 'magia bola de fuego'),
    'ice-spell': _e(3, 'Frozen ice cracks and shatters, sharp glassy crunch, close recording', 'magia hielo'),
    'lightning': _e(3, 'Lightning bolt strikes very close, sharp electric crack, then sizzling electricity, no rain', 'rayo magia'),
    'heal': _e(3, 'Healing spell, gentle warm synth swell with glittering bells, fantasy game', 'curar magia vida'),
    # game and interface
    'coin-pickup': _e(2, 'Video game coin pickup, two quick bright bell notes going up, short', 'moneda recoger'),
    'level-up': _e(3, 'Video game level up jingle, short ascending arpeggio, bright bells and sparkles', 'subir de nivel'),
    'achievement': _e(3, 'Achievement unlocked, short uplifting synth and bell melody, game sound', 'logro exito'),
    'power-up': _e(3, 'Video game power up, rising synth sweep with a bright finish', 'poder mejora'),
    'jump': _e(1, 'Cartoon jump, one quick springy upward boing, playful video game sound effect', 'salto saltar', one=True),
    'wrong': _e(2, 'Game show wrong answer buzzer, one loud flat electronic buzz', 'error fallo incorrecto'),
    'denied': _e(2.5, 'Error beep, two short low electronic tones going down, computer interface', 'error denegado'),
    'notify': _e(2, 'Soft marimba notification, two notes, clean and gentle', 'notificacion aviso mensaje'),
    'mouse-click': _e(.6, 'One computer mouse click, short crisp plastic click, close dry recording', 'clic raton', one=True),
    'button': _e(.6, 'A button pressed once, short soft plastic click, close recording', 'boton clic interfaz', one=True),
    'pop': _e(.6, 'Mouth pop, one short round pop, close dry recording', 'pop burbuja aparecer', one=True),
    # motion design
    'whoosh': _e(2, 'One fast clean whoosh of air passing by, short cinematic transition', 'whoosh transicion movimiento'),
    'whoosh-deep': _e(3, 'One slow deep whoosh, heavy low air movement passing by, cinematic transition', 'whoosh grave transicion'),
    'riser': _e(4, 'Cinematic riser, tension building up from low to high, noise and strings swelling, ends abruptly at the peak', 'subida tension'),
    'reverse': _e(3, 'Reverse cymbal swell, airy suction growing louder, ends abruptly at the peak, transition', 'inverso succion transicion'),
    'boom': _e(4, 'Deep sub bass drop, one low boom falling in pitch with a long smooth tail, movie trailer', 'grave bajo caida'),
    'glitch': _e(2, 'Digital glitch, short bursts of distorted data noise, stutter, futuristic interface', 'glitch fallo digital'),
    'sparkle': _e(3, 'Fairy magic, twinkling sparkles and a soft airy whoosh', 'brillo destellos'),
    # places
    'city': _e(12, 'Busy city street, cars passing, distant horns and people walking, stereo field recording', 'ciudad calle trafico ambiente', loop=True),
    'cafe': _e(12, 'Busy cafe interior, murmur of people talking, cups and plates clinking, stereo recording', 'cafeteria gente ambiente', loop=True),
    'crowd': _e(6, 'A large stadium crowd cheers and applauds loudly, excited, wide stereo recording', 'publico aplausos multitud'),
    'cave': _e(12, 'Dark cave ambience, low airy rumble, distant water drops with long echo, eerie', 'cueva ambiente', loop=True),
    'spaceship': _e(12, 'Inside a spaceship, low steady engine hum, soft electronic beeps, air ventilation, science fiction ambience', 'nave espacial ambiente', loop=True),
}


def _m(say, es, seconds=45):
    return {'say': say, 'seconds': seconds, 'es': es}


MUSIC = {
    'village': _m('Genre: Folk, Genre: Orchestral, a warm cosy village theme for a fantasy video game, Instruments: acoustic guitar, flute, light strings, hand percussion, gentle, happy and nostalgic, 96 BPM', 'pueblo aldea tranquilo'),
    'battle': _m('Genre: Orchestral, Genre: Epic, an intense battle theme for a fantasy video game, Instruments: driving strings, brass, taiko drums, heroic and urgent, 150 BPM', 'batalla combate pelea'),
    'boss': _m('Genre: Orchestral, Genre: Metal, a dark boss fight theme for a video game, Instruments: distorted guitars, choir, heavy drums, low brass, aggressive and relentless, 160 BPM', 'jefe final'),
    'explore': _m('Genre: Orchestral, Genre: Ambient, an open world exploration theme for a video game, Instruments: soft piano, strings, harp, airy pads, wonder and calm adventure, 80 BPM', 'explorar mundo abierto aventura'),
    'dungeon': _m('Genre: Dark Ambient, a mysterious dungeon theme for a video game, Instruments: low drones, cello, distant bells, sparse percussion, tense and lonely, 70 BPM', 'mazmorra cueva misterio'),
    'simulator': _m('Genre: Pop, a cheerful bouncy background track for a casual simulator game, Instruments: ukulele, marimba, claps, bass, glockenspiel, playful and sunny, 115 BPM', 'simulador tycoon alegre roblox'),
    'obby': _m('Genre: Electronic, Genre: Pop, an energetic fun track for a platform game, Instruments: bright synth plucks, punchy drums, funky bass, positive and fast, 128 BPM', 'obby plataformas divertido roblox'),
    'chiptune': _m('Genre: Chiptune, a catchy 8-bit video game level theme, Instruments: square wave lead, triangle bass, noise drums, upbeat and nostalgic, 140 BPM', '8 bits retro pixel'),
    'lofi': _m('Genre: Lo-fi Hip Hop, a relaxing beat, Instruments: dusty electric piano, warm bass, soft vinyl drums, mellow and cosy, 80 BPM', 'lofi relajante estudiar'),
    'horror': _m('Genre: Horror, a creepy ambient horror game track, Instruments: dissonant strings, low rumble, music box, unsettling and slow, 60 BPM', 'terror miedo'),
    'racing': _m('Genre: Drum and Bass, a high speed racing game track, Instruments: fast breakbeats, reese bass, energetic synths, adrenaline, 174 BPM', 'carreras velocidad'),
    'cyberpunk': _m('Genre: Synthwave, Genre: Cyberpunk, a dark futuristic city track, Instruments: analog bass arpeggio, gated drums, neon synth pads, cool and driving, 105 BPM', 'futurista ciudad neon'),
    'tavern': _m('Genre: Celtic, a lively medieval tavern tune, Instruments: fiddle, accordion, bodhran, lute, cheerful dance, 120 BPM', 'taberna medieval'),
    'desert': _m('Genre: World, a desert kingdom theme for an adventure game, Instruments: oud, ney flute, darbuka, strings, mysterious and proud, 95 BPM', 'desierto'),
    'snow': _m('Genre: Ambient, Genre: Orchestral, a snowy mountain theme for a video game, Instruments: celesta, soft choir, harp, warm strings, calm and magical, 75 BPM', 'nieve invierno'),
    'puzzle': _m('Genre: Minimal, a light thoughtful puzzle game track, Instruments: pizzicato strings, marimba, soft synth, curious and calm, 100 BPM', 'puzle pensar'),
    'menu': _m('Genre: Cinematic, a beautiful main menu theme for a fantasy game, Instruments: solo piano, cello, string orchestra, emotional and hopeful, 72 BPM', 'menu principal emotivo'),
    'shop': _m('Genre: Bossa Nova, a relaxed item shop theme for a video game, Instruments: nylon guitar, electric piano, brushed drums, upright bass, friendly, 110 BPM', 'tienda'),
    'stealth': _m('Genre: Spy Jazz, a sneaky stealth game track, Instruments: muted bass line, finger snaps, vibraphone, light percussion, tense and cool, 90 BPM', 'sigilo espia'),
    'victory': _m('A short triumphant victory fanfare for a video game, Instruments: brass, timpani, strings, cymbal, heroic ending, 120 BPM', 'victoria ganar', 7),
}

KIT = [  # for the sound-effects skill: category, idea, how many, seconds before the loudest moment, length tag
    ('whoosh', 'whoosh', 3, .09, 'short'), ('whoosh', 'whoosh-deep', 1, .16, 'long'), ('transition', 'reverse', 1, None, None), ('pop', 'pop', 3, None, None),
    ('click', 'mouse-click', 2, None, None), ('click', 'button', 1, None, None), ('typing', 'typing', 1, None, None), ('riser', 'riser', 2, None, None),
    ('impact', 'hit-cinematic', 2, None, None), ('impact', 'boom', 1, None, None), ('tick', 'switch', 2, None, None), ('ding', 'notify', 2, None, None),
    ('ding', 'achievement', 1, None, None), ('glitch', 'glitch', 2, None, None), ('ui-blip', 'coin-pickup', 1, None, None), ('ambience', 'cave', 1, None, None)]
