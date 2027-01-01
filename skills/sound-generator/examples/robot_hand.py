"""A robot hand closing: a small motor, then metal fingers touching one after another.
    sfx run examples/robot_hand.py fingers=5"""
from engine import *
from engine.sounds.machines import servo

OPTIONS = {'space': 'studio', 'distance': 0.5, 'floor': -58, 'about': 'a small robot hand closing, servo motors and clicks'}


def build(rng, dur=0.7, fingers=4):
    motor = servo(rng, dur, 0.35)
    taps = []
    for i in range(int(fingers)):
        f = np.sort(rng.uniform(900, 9000, 12))                       # a dozen short unrelated modes = small metal part
        joint = Body(f, .12 * (2500 / f) ** .5, rng.uniform(.2, 1, 12))
        taps.append((strike(rng, joint, .9, rng.uniform(.6, 1), click=.6, width=.4), dur * .92 + i * .024, -5 - 1.5 * i, rng.uniform(-.4, .4)))
    return mix((motor, 0, -6), *taps)
