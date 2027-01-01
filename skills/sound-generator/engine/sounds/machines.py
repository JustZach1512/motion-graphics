"""Mechanical and electrical things."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


@sound('camera', 'machines', 'Camera shutter: mirror, curtain, and the little motor.', want=('Camera', 'Single-lens reflex camera', 'Mechanisms', 'Clicking'), space='desk', distance=0.25, floor=-62.0, shots='how many', motor='film or mirror motor 0..1')
def camera(rng, shots=1, motor=0.5):
    L, t = [], 0.0
    for _ in range(int(shots)):
        L += [(clack(rng, .011, 800, 16000, 6, -.5, 1350, .010, .5), t, 0), (thud(rng, .05, 190, 1100, .03, .01, -3), t, -10),
              (clack(rng, .013, 1000, 17000, 6, 0, 1900, .010, .5), t + rng.uniform(.060, .085), -1), (clack(rng, .006, 1800, 17000, 3, 0, 3000, .006, .5), t + rng.uniform(.10, .125), -9)]
        if motor:
            d = .16
            n = n_of(d)
            w = stick_slip(rng, d, np.linspace(330, 420, n), .05, .7, .05) * np.hanning(n) ** .5
            L.append((_u(ring(Body([1700, 2600, 3900, 5600], [.006] * 4, [1, .9, .7, .5]), w, n, .3, rng)), t + .11, -21 + 9 * motor))
        t += rng.uniform(.19, .22)
    return mix(*L)


@sound('clock', 'machines', 'Clock ticking. Loops at a whole number of ticks.', want=('Tick-tock', 'Clock', 'Tick', 'Mechanisms', 'Wood block'), space='room', distance=0.3, mode='loop', lufs=-30, floor=-52.0, dur='loop length in seconds', every='seconds per tick', big='0 watch .. 1 grandfather clock')
def clock(rng, dur=8.0, every=1.0, big=0.5):
    k = 3.4 ** (.5 - big)
    case = body(rng, 'hardwood', 'shell', 230 * k, 46, 1.9, .45)
    gear = body(rng, 'brass', 'plate', 1100 * k, 60, 24, .6)
    L = []
    for i in range(int(dur / every) + 2):
        a = i % 2
        for dt, g in ((0, .45), (rng.uniform(.007, .010), 1.0), (rng.uniform(.017, .024), .35)):     # drop, lock, recoil
            L += [(strike(rng, gear.scaled(1.0 if a else 1.09), .88, g, click=.5, width=.25), i * every + dt, 0), (strike(rng, case.scaled(1.0 if a else 1.06), .62, g, width=.3), i * every + dt, -4), (clack(rng, .004, 1100 * k, 14000, 3, -1, 2200 * k, .004, .5), i * every + dt, 2 + 20 * np.log10(g))]
    return mix(*L, n=n_of(dur))


# a building block only: on its own it did not pass the listening test
def servo(rng, dur=0.9, size=0.4, moves=1):
    n = n_of(dur)
    u = t_of(n) / dur
    v = np.zeros(n)
    edges = np.sort(np.concatenate([[0], rng.uniform(.2, .8, int(moves) - 1), [1]]))
    for a, b in zip(edges[:-1], edges[1:]):
        q = np.clip((u - a) / (b - a), 0, 1)
        v += np.clip(q / .12, 0, 1) * np.clip((1 - q) / .16, 0, 1) * ((u >= a) & (u < b)) * rng.uniform(.75, 1.1)
    rpm = 150 * 2.6 ** (.5 - size)
    f = rpm * (.25 + .75 * v) * np.exp(.015 * wander(rng, n, 25))
    teeth = stick_slip(rng, dur, f * 7, .03, .75, .015) + .6 * stick_slip(rng, dur, f * 2.0, .05, .6, .03)
    shell = body(rng, 'plastic', 'shell', 420 * 2.2 ** (.5 - size), 60, 1.6, .5) + Body([1500, 2300, 3600, 5200], [.012] * 4, [1, .8, .6, .4])
    g = ring(shell, teeth * v ** .6, n + n_of(.05), .35, rng)
    br = paint2(rng, n, lambda t, fr: np.interp(t, t_of(n)[::200], v[::200]) * ridge(fr, 2600, 6, 6), nfft=512, shimmer=.5, rate=60, coherence=.4)
    return mix((_u(g), 0, 0), (_u(br), 0, -9), (clack(rng, .006, 900, 13000, 3, -1, 1500, .008), 0, -9), (clack(rng, .009, 700, 13000, 4, -1, 1100, .010), dur * .985, -4))


@sound('engine', 'machines', 'Combustion engine idling or revving. Loops when dur is long.', want=('Engine', 'Vehicle', 'Idling', 'Motor vehicle (road)', 'Car', 'Motorcycle', 'Accelerating, revving, vroom', 'Truck', 'Heavy engine (low frequency)', 'Medium engine (mid frequency)'), space='open', distance=0.5, mode='loop', lufs=-22, floor=-56.0,
       dur='loop length in seconds', rpm='900 idle .. 6000', cylinders='1 moped, 2 motorbike, 4 car, 8 truck or V8', rough='0 smooth .. 1 rattling', rev='0 steady .. 1 throttle going up and down')
def engine(rng, dur=6.0, rpm=1100.0, cylinders=2, rough=0.45, rev=0.0):
    n = n_of(dur)
    R = rpm * np.exp(.010 * wander(rng, n, 3) + rev * .55 * (1 + np.clip(wander(rng, n, .5, .5, 2), -1, 1.6)) * .6)
    fire = R / 60 * cylinders / 2
    ph = np.cumsum(fire) / SR
    k = np.floor(ph).astype(int)
    pos = np.nonzero(np.diff(k))[0]
    amp = np.exp(rng.normal(0, .07 + .20 * rough, int(cylinders)))           # no two cylinders are equal
    late = rng.normal(0, .0005 + .0018 * rough, int(cylinders))
    p = np.zeros(n + 4000)
    m = n_of(.0052)
    for i, q in enumerate(pos):
        c = i % int(cylinders)
        w = np.exp(-np.arange(m) / (m * .22)) * (1 - np.exp(-np.arange(m) / (m * .05)))
        place(p, w * (1 + .5 * noise(rng, m, -3)), int(q + late[c] * SR + rng.normal(0, 8)), amp[c] * np.exp(rng.normal(0, .08)))
    p = p[:n]
    # exhaust: a long pipe and a muffler
    pipe = Body(np.array([78, 157, 238, 317, 480, 640]) * (1.3 if cylinders < 4 else 1) * np.exp(rng.normal(0, .03, 6)), [.07, .06, .05, .04, .03, .025], [1, .9, .8, .55, .4, .3])
    ex = ring(pipe, hp(p, 20), n, .25, rng)
    ex = drive(_u(ex) + .35 * _u(stereo(lp(p, 2200))), 2.2)
    chug = envelope(p, 2.5)
    gas = paint2(rng, n, lambda t, f: ridge(f, 780, 6, 5.5), nfft=512, shimmer=.5, rate=30, coherence=.4) * (chug / chug.max())[:, None]
    L = [(_u(ex), 0, 0), (_u(gas), 0, -10 + 5 * rough)]
    clat = cloud(rng, dur, lambda t: 26 * rough * np.interp(t, t_of(n)[::500], fire[::500]) ** .9, [clack(rng, .003, 1400, 11000, 2, -1, 2300, .008, .6)[:, 0] for _ in range(14)], 2.6, width=.5)
    L.append((_u(clat), 0, -25 + 11 * rough))
    belt = np.sin(TAU * np.cumsum(R / 60 * 11.0) / SR) + .5 * np.sin(TAU * np.cumsum(R / 60 * 23.0) / SR)
    L.append((stereo(belt * (1 + .3 * wander(rng, n, 9))), 0, -41 + 8 * rough))
    return mix(*L, n=n)


@sound('electricity', 'machines', 'Sparks, arcs and electric hum.', want=('Buzz', 'Hum', 'Mains hum', 'Crackle', 'Static', 'Electric shaver, electric razor', 'Noise', 'Firecracker', 'Sizzle', 'Fireworks'), space='studio', distance=0.7, floor=-60.0,
       kind='arc (Tesla coil), spark (one snap), hum (transformer)', dur='seconds', power='0..1')
def electricity(rng, kind='arc', dur=1.2, power=0.6):
    n = n_of(dur)
    t = t_of(n)
    if kind == 'spark':
        x = mix((clack(rng, .006, 1200, 18000, 5, 1.5, None, width=.6), 0, 0), (crackle(rng, .14, lambda q: 800 * np.exp(-q / .03), 2000, 15000, .0001, .0009, 1.3), 0, -5), (thud(rng, .05, 180, 5000, .03, .008, -1.5), 0, -8))
        return x
    beat = np.abs(np.sin(TAU * 50 * t + .4 * np.sin(TAU * .7 * t)))           # everything breathes at twice the mains
    hum = sum(a * np.sin(TAU * 50 * q * t + rng.uniform(0, 6)) for q, a in ((1, .3), (2, 1), (4, .55), (6, .38), (8, .2), (10, .14), (14, .08), (20, .04)))
    hum = drive(hum * (1 + .012 * wander(rng, n, 3)), .8 + .8 * power)
    if kind == 'hum':
        rattle = stick_slip(rng, dur, 100, .01, .8, .004)
        return mix((stereo(_u(hum)), 0, 0), (_u(ring(body(rng, 'steel', 'plate', 420, 90, 14, .55), rattle, n, .4, rng)), 0, -27 + 8 * power), (_u(wide_noise(rng, n, -3, 100, 9000, .3)), 0, -30))
    on = np.clip(wander(rng, n, 9, .6, 4) * .9 + .25 + .7 * power, 0, 1.4)
    gate = beat ** 3 * on
    g = lambda q: np.interp(q, t[::24], gate[::24])
    fizz = crackle(rng, dur, lambda q: 4200 * g(q), 1500, 16000, .0001, .0007, 1.35, burst=.35)
    air = paint2(rng, n, lambda q, f: g(q) * ridge(f, 4200, 5, 6), nfft=256, shimmer=.9, rate=90, coherence=.35)
    pops = crackle(rng, dur, lambda q: 24 * power * (on[np.minimum((np.asarray(q) * SR).astype(int), n - 1)] > .9), 600, 9000, .0005, .004, 1.1)
    return mix((_u(fizz), 0, 0), (_u(air), 0, -5), (_u(pops), 0, -3), (stereo(_u(hum * (.4 + .6 * on))), 0, -25))


# a building block only: on its own it did not pass the listening test
def static(rng, dur=5.0, broken=0.15, whistle=0.15):
    n = n_of(dur)
    x = paint2(rng, n, lambda t, f: ridge(f, 2600, 2.5, 3.5) * (f < 9500), nfft=512, shimmer=.20, rate=35, coherence=.7)
    g = np.clip(1 + broken * 1.3 * wander(rng, n, 6, .4, 5), .03, 2)
    sp = crackle(rng, dur, 20 + 90 * broken, 700, 6000, .0003, .002, 1.3)[:n]
    L = [(_u(x) * g[:, None], 0, 0), (_u(sp), 0, -16 + 14 * broken)]
    if whistle:
        f = 1100 * np.exp(.55 * wander(rng, n, .5, .7, 4))
        L.append((stereo(np.sin(TAU * np.cumsum(f) / SR) * np.clip(wander(rng, n, 1.1), 0, 1.5)), 0, -32 + 14 * whistle))
    return drive(mix(*L, n=n), 1.4)


@sound('vinyl', 'machines', 'Record surface noise: crackle and warm hiss. Loops under anything.', want=('Crackle', 'Static', 'Noise', 'Typing'), space='none', mode='loop', lufs=-38, dur='loop length in seconds', dust='0 clean .. 1 flea market')
def vinyl(rng, dur=8.0, dust=0.4):
    n = n_of(dur)
    c = crackle(rng, dur, 14 + 60 * dust, 900, 9000, .0001, .0009, 1.25, burst=.25, width=.4)[:n]
    h = wide_noise(rng, n, -3.5, 60, 9000, .5)
    r = paint(rng, n, lambda t, f: ridge(f, 38, 8, 9), nfft=4096, shimmer=.4, rate=1.2)
    wob = 1 + .35 * np.sin(TAU * .555 * t_of(n))
    return mix((_u(c), 0, 0), (h / rms(h), 0, -37), (_u(r) * wob, 0, -19), n=n)


@sound('tape_stop', 'machines', 'Anything musical grinding to a halt. Also good as a comic fail.', want=('Music', 'Scratching (performance technique)', 'Sound effect', 'Effects unit'), space='none', dur='seconds', up='1 starts up instead of stopping')
def tape_stop(rng, dur=0.9, up=0):
    m = n_of(dur * 1.1)
    src = sum(saw_choir(rng, f, m, 5, .006, .004, bright=.55) for f in (110, 164.8, 220, 277.2)) + .25 * wide_noise(rng, m, -3)
    u = np.linspace(0, 1, n_of(dur))
    r = np.maximum(1 - u ** 1.5, .002)
    x = varispeed(_u(src), r)
    x = fit(x, n_of(dur)) * np.clip((1 - u) / .08, 0, 1)[:, None]
    return reverse(x) if up else mix((x, 0, 0), (clack(rng, .008, 500, 6000, 3, -2, 900, .02), dur * .96, -20))


@sound('steam', 'machines', 'Gas or air under pressure: valves, brakes, spray cans.', want=('Steam', 'Hiss', 'Spray', 'Air brake', 'White noise'), space='studio', distance=0.7, floor=-60.0, dur='seconds', pressure='0 leak .. 1 blast')
def steam(rng, dur=1.8, pressure=0.6):
    n = n_of(dur)
    e = lambda t: (1 - np.exp(-np.maximum(t, 0) / .035)) * np.exp(-np.maximum(t - dur * .62, 0) / (dur * .11)) * np.clip((dur - t) / .05, 0, 1)
    x = paint2(rng, n, lambda t, f: e(t) * ridge(f, (4200 + 2600 * pressure) * (.6 + .4 * e(t)), 5, 4), nfft=512, shimmer=.12, rate=30, coherence=.35)
    w = paint(rng, n, lambda t, f: e(t) ** 2 * sum(np.exp(-.5 * (np.log2(np.maximum(f, 1) / (q * (.9 + .1 * e(t)))) / .045) ** 2) for q in (2300, 3650)), nfft=1024, shimmer=.3, rate=20)
    low = paint(rng, n, lambda t, f: e(t) ** 1.5 * ridge(f, 260, 7, 8), nfft=1024, shimmer=.6, rate=20)
    return mix((_u(x), 0, 0), (_u(w), 0, -24), (_u(low), 0, -25 + 9 * pressure), (clack(rng, .006, 900, 14000, 3, 0, 1700, .01), 0, -14))


@sound('alarm', 'machines', 'Alarms and sirens, through a real horn in a real place.', want=('Alarm', 'Siren', 'Buzzer', 'Civil defense siren', 'Smoke detector, smoke alarm', 'Fire alarm', 'Alarm clock', 'Police car (siren)', 'Emergency vehicle', 'Foghorn'), space='warehouse', distance=5.0, floor=-58.0, kind='buzzer, siren, bell, beacon', dur='seconds')
def alarm(rng, kind='siren', dur=3.0):
    n = n_of(dur)
    t = t_of(n)
    horn = [(620, 200, 0), (1250, 350, 0), (2300, 600, -3), (3600, 900, -9)]
    if kind == 'bell':
        b = body(rng, 'brass', 'bell', 830, 14, 2.2, .7)
        L = [(strike(rng, b, .85, rng.uniform(.8, 1), click=.4, width=.4, dur=.6), k / 17.0 * rng.uniform(.998, 1.002)) for k in range(int(dur * 17))]
        return mix(*L)
    if kind == 'siren':
        f = 330 + 420 * (1 - np.exp(-t / .9)) * (.5 - .5 * np.cos(TAU * np.minimum(t / dur, 1)) * .55 + .2)
        y = saw_choir(rng, f, n, 3, .0015, .001, bright=.7)
    elif kind == 'beacon':
        p = (t % 1.0) < .42
        y = saw_choir(rng, np.where(p, 740, 740), n, 2, .001, .0005, bright=.7) * np.convolve(p.astype(float), np.hanning(400) / 199.5, 'same')[:, None]
    else:
        p = (t % .9) < .55
        y = (saw_choir(rng, 155, n, 3, .003, .002, bright=.9) + saw_choir(rng, 233, n, 2, .003, .002, bright=.9)) * np.convolve(p.astype(float), np.hanning(300) / 149.5, 'same')[:, None]
    y = drive(formant(_u(y), horn), 3.0)
    return fade(y, .02, .15)
