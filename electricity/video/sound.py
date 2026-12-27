"""Makes the whole sound of a video: the music, the sound effects and, in one of the two videos, the voice.

Nothing is downloaded and no song is used. Every sound is calculated here from sine waves and noise.
    python electricity/video/sound.py <work folder>          reads plan.json, writes sound.wav
"""
import json
import sys
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

R, BEAT = 48000, 0.6                                        # sound values per second, seconds per beat (100 beats a minute)
RNG = np.random.default_rng(7)


def time(seconds): return np.arange(int(seconds * R)) / R
def noise(seconds): return RNG.standard_normal(int(seconds * R))
def hertz(note): return 440 * 2 ** ((note - 69) / 12)
def rms(x): return np.sqrt((x ** 2).mean())


def fade(x, seconds=0.004):
    """No click at the start and the end."""
    return x * np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (seconds * R))


def band(x, low, high):
    """Keeps only the pitches between low and high."""
    kind, cut = ("lowpass", high) if not low else ("highpass", low) if not high else ("bandpass", [low, high])
    return sosfilt(butter(2, cut, kind, fs=R, output="sos"), x)


def slide(start, end, seconds, speed):
    """A sine wave whose pitch falls or rises from start to end."""
    return np.sin(2 * np.pi * np.cumsum(end + (start - end) * np.exp(-time(seconds) / speed)) / R)


# ---- Instruments
@lru_cache(None)
def kick():
    x = fade(slide(150, 47, 0.32, 0.035) * np.exp(-time(0.32) / 0.11))
    x[:480] += 0.3 * fade(band(noise(0.01), 1500, 6000))
    return x * 0.62


@lru_cache(None)
def clap():
    t = time(0.22)
    return fade(band(noise(0.22), 900, 5200) * (np.exp(-t / 0.055) + 0.7 * np.exp(-(t % 0.012) / 0.003) * (t < 0.036))) * 0.8


@lru_cache(None)
def hat(ring=False):
    return fade(band(noise(0.2), 7500, None) * np.exp(-time(0.2) / (0.07 if ring else 0.018)), 0.001) * 0.7


@lru_cache(None)
def bass(note, seconds):
    t, f = time(seconds), 2 * np.pi * hertz(note)
    return fade(np.tanh(1.6 * (0.7 * np.sin(f * t) + 0.5 * np.sin(2 * f * t) + 0.25 * np.sin(3 * f * t) + 0.12 * np.sin(5 * f * t)) * np.exp(-t / 0.45)), 0.008) * 0.34


@lru_cache(None)
def piano(note, seconds):
    """An electric piano: one sine wave bends another one, less and less."""
    t, f = time(seconds), 2 * np.pi * hertz(note)
    return fade((np.sin(f * t + 1.5 * np.exp(-t / 0.25) * np.sin(f * t)) + 0.06 * np.exp(-t / 0.05) * np.sin(14 * f * t)) * np.exp(-t / 0.7), 0.005) * 0.42


@lru_cache(None)
def wood(note):
    t, f = time(0.7), 2 * np.pi * hertz(note)
    return fade(np.sin(f * t) * np.exp(-t / 0.2) + 0.45 * np.sin(4 * f * t) * np.exp(-t / 0.05), 0.002) * 0.5


@lru_cache(None)
def pad(note, seconds):
    t, f = time(seconds), 2 * np.pi * hertz(note)
    x = sum(np.sin(f * n * d * t + n) / n ** 1.7 for n in range(1, 7) for d in (0.997, 1, 1.0035))
    return x * np.minimum(1, np.minimum(t / 0.5, (seconds - t) / 0.5)) * 0.07


# ---- Sound effects. long is only used by the ones that take time
def effect(name, long):
    ring = lambda f, seconds, speed: np.sin(2 * np.pi * f * time(seconds)) * np.exp(-time(seconds) / speed)
    burst = lambda low, high, seconds, speed: band(noise(seconds), low, high) * np.exp(-time(seconds) / speed)
    if name == "tick": return fade(burst(1500, 6000, 0.05, 0.004) + 0.5 * ring(820, 0.05, 0.01), 0.0005) * 0.6
    if name == "key": return fade(burst(2200, 7000, 0.04, 0.005) + 0.45 * ring(240, 0.04, 0.012), 0.0005) * 0.55
    if name == "tap": return fade(slide(950, 380, 0.09, 0.02) * np.exp(-time(0.09) / 0.03), 0.001) * 0.5
    if name == "pop": return fade(slide(280, 760, 0.1, 0.03) * np.exp(-time(0.1) / 0.035), 0.002) * 0.5
    if name == "blip": return fade(ring(880, 0.07, 0.025), 0.002) * 0.3
    if name == "ding": return fade(sum(a * ring(1318.5 * k, 1.4, d) for k, a, d in ((1, 1, 0.45), (2, 0.45, 0.25), (3.01, 0.2, 0.12), (0.5, 0.35, 0.5))), 0.002) * 0.22
    if name == "paper": return fade(band(noise(0.09), 1400, 7500) * np.sin(np.pi * time(0.09) / 0.09) ** 2, 0.002) * 0.45
    if name == "hit": return np.tanh(1.8 * slide(170, 52, 0.4, 0.04) * np.exp(-time(0.4) / 0.12)) * 0.75 + fade(burst(300, 3500, 0.4, 0.03)) * 0.35
    if name == "boom": return np.tanh(2.2 * slide(120, 36, 1.5, 0.09) * np.exp(-time(1.5) / 0.5)) * 0.9 + fade(burst(120, 2600, 1.5, 0.14)) * 0.45
    if name == "switch":
        x = burst(1200, 5000, 0.03, 0.003)
        return np.concatenate([x[:400] * 0.5, x]) * 0.6
    k = time(long) / long
    if name == "count":                                      # many quick ticks, louder and louder
        x = np.zeros(len(k) + 4800)
        for i in range(int(long / 0.05)):
            one, at = effect("tick", 0) * (0.35 + 0.3 * i * 0.05 / long), int(i * 0.05 * R)
            x[at:at + len(one)] += one
        return x
    if name == "riser": return fade((band(noise(long), 900, 9000) * 0.3 + 0.35 * np.sin(2 * np.pi * np.cumsum(180 * 5 ** k) / R)) * k ** 2.4, 0.01) * 0.6
    if name == "whoosh":                                     # noise that moves from low to high and back
        n = noise(long)
        x = sum(band(n, f * 0.7, f * 1.4) * np.exp(-((4.2 * np.sin(np.pi * k) - i) ** 2) / 1.2) for i, f in enumerate((250, 500, 1000, 2000, 4000)))
        return x * np.sin(np.pi * k) ** 1.5 * 0.55
    raise ValueError(name)


def put(track, at, sound, loud=1.0, side=0.0):
    """Adds a sound to a stereo track. side: -1 left, 1 right."""
    i = max(0, round(at * R))
    sound = sound[:max(0, track.shape[1] - i)]
    track[0, i:i + len(sound)] += sound * loud * min(1, 1 - side)
    track[1, i:i + len(sound)] += sound * loud * min(1, 1 + side)


# ---- The music. Every part begins on a cut of the video
CHORDS = {"tease": [(57, 60, 64, 67)], "heavy": [(57, 60, 64, 69), (53, 57, 60, 65)],
          "groove": [(53, 57, 60, 64), (55, 59, 62, 64), (57, 60, 64, 67), (52, 55, 59, 62)], "night": [(57, 60, 64, 71), (53, 57, 60, 67)]}
TUNE = [76, None, 74, 72, None, 71, 72, None, 74, None, 79, None, 76, None, None, None]


def make_music(plan, length):
    at = {line["id"]: line["from"] for line in plan["story"]}
    end, back = plan["story"][-1]["end"] + 0.4, at["fix"]
    drum, soft, wet, kicks = np.zeros((2, length)), np.zeros((2, length)), np.zeros((2, length)), []

    def beat_drum(t, loud):
        kicks.append(t)
        put(drum, t, kick(), loud)

    for kind, start, stop in (("tease", 0, at["one"]), ("heavy", at["boom"], back), ("groove", back + 1.5, at["homes"]), ("night", at["homes"], at["safe"]),
                              ("groove", at["safe"], at["perfect"]), ("groove", at["ten"], end)):
        for k in range(int((stop - start - 0.05) / (BEAT / 4)) + 1):                     # k counts quarter beats
            t, beat, left = start + k * BEAT / 4, k / 4 % 4, stop - start - k * BEAT / 4
            chord = CHORDS[kind][k // 16 % len(CHORDS[kind])]
            on = lambda *beats: any(abs(beat - b) < 0.01 for b in beats)
            if kind == "tease":
                if k % 2 == 0: put(drum, t, hat(), 0.5, 0.3)
                if k % 4 == 0: put(soft, t, bass(33, 0.4), 0.5)
                if k % 16 == 0:
                    for n in chord: put(wet, t, pad(n, min(2.9, left + 0.3)), 0.8)
            elif kind == "heavy":
                if on(0, 2.5): beat_drum(t, 1)
                if on(2): put(drum, t, clap(), 0.8); put(wet, t, clap(), 0.4)
                if k % (2 if t < at["late"] else 1) == 0: put(drum, t, hat(), 0.6 if k % 4 == 0 else 0.4, -0.3)
                if on(0, 1.5, 2.5): put(soft, t, bass(chord[0] - 24, min(0.8, left)), 0.9)
                if on(0, 0.75, 1.5):
                    for n in chord: put(wet, t, piano(n, 0.5), 0.5)
            elif kind == "groove":
                if on(0, 1.75, 2.5): beat_drum(t, 0.95)
                if on(1, 3): put(drum, t, clap(), 0.75); put(wet, t, clap(), 0.3)
                if k % 2 == 0: put(drum, t, hat(k % 4 == 2), 0.6 if k % 4 == 2 else 0.4, 0.35)
                elif k % 4 == 3: put(drum, t, hat(), 0.25, -0.35)
                if on(0, 0.75, 1.75, 2.5, 3.5): put(soft, t, bass(chord[0] - (12 if on(3.5) else 24), min(0.38, left)), 0.8)
                if on(0.5, 1.5, 2.25, 3.25):
                    for i, n in enumerate(chord): put(wet, t, piano(n, 0.45), 0.5, (i - 1.5) / 5)
                quiet = at["ten"] <= t < at["next"]                                       # no tune while the chart is explained
                if k % 2 == 0 and not quiet and TUNE[k // 2 % 16]: put(wet, t, wood(TUNE[k // 2 % 16]), 0.55, 0.2)
            else:
                if k % 16 == 0:
                    for i, n in enumerate(chord): put(wet, t, pad(n, min(2.9, left + 0.3)), 1.1, (i - 1.5) / 3)
                    put(soft, t, bass(chord[0] - 24, min(1.6, left)), 0.6)
                if k % 2 == 0: put(wet, t, wood(chord[k // 2 * 3 % 4] + 12 * (1 + k // 2 % 2)), 0.45, 0.5 * np.sin(k))
                if t >= at["hidden"] and k % 4 == 2: put(drum, t, hat(), 0.4, 0.3)
                if t >= at["hidden"] and on(0, 2): beat_drum(t, 0.6)
    for i, n in enumerate((41, 53, 57, 60, 64, 72)): put(wet, end, piano(n, min(2.4, length / R - end)), 0.8, (i - 2.5) / 6)
    put(drum, end, kick())

    # A room: every sound comes back many times, weaker and weaker
    room = np.stack([fade(band(noise(1.3), 200, 5500) * np.exp(-time(1.3) / 0.28)) for _ in range(2)])
    room /= np.sqrt((room ** 2).sum(1, keepdims=True))
    wet += 0.32 * np.stack([fftconvolve(wet[c], room[c])[:length] for c in range(2)])
    dip = np.ones(length)                                    # the other instruments step back for a moment at every kick
    for t in kicks:
        i = round(t * R)
        n = min(int(0.3 * R), length - i)
        dip[i:i + n] = np.minimum(dip[i:i + n], 1 - 0.4 * np.exp(-np.arange(n) / R / 0.09))
    music = drum * 0.75 + (soft + wet) * dip
    i, n = round(back * R), R                                # the days run backwards, so the music does too, at double speed
    for c in range(2): music[c, i:i + n] = fade(band(resample_poly(music[c, i - 2 * n:i][::-1], 1, 2), 300, 6000), 0.03) * 0.9
    return music


def make_voice(plan, length, folder):
    track = np.zeros(length)
    for line in plan["story"]:
        with wave.open(str(folder / f"{line['id']}.wav")) as w:
            x = resample_poly(np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768, R, w.getframerate())
        x = band(x, 75, None)
        x = x + 0.25 * band(x, 3000, 9000)                                                # no rumble, clearer consonants
        level = np.sqrt(np.maximum(1e-9, sosfilt(butter(1, 12, fs=R, output="sos"), x ** 2)))
        x = x / np.maximum(level, 0.05) ** 0.35                                           # quiet and loud words closer together
        x = fade(x * 0.12 / rms(x[np.abs(x) > 0.01]), 0.01)
        i = round(line["start"] * R)
        track[i:i + len(x)] += x[:length - i]
    return track


def main():
    work = Path(sys.argv[1])
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    length = round(plan["seconds"] * R)
    music, effects = make_music(plan, length), np.zeros((2, length))
    for i, (at, name, loud, long) in enumerate(plan["sounds"]):
        if name != "rewind": put(effects, at, effect(name, long), loud, 0 if name in ("boom", "hit", "ding", "riser") else 0.25 * (-1) ** i)
    music *= (0.13 if plan["silent"] else 0.05) / rms(music)
    if plan["silent"]:
        mix = music + effects * 0.42
    else:
        voice = make_voice(plan, length, Path(__file__).parent / "voice")
        talk = np.minimum(1, sosfilt(butter(1, 4, fs=R, output="sos"), np.abs(voice)) / 0.05)          # music goes down while someone talks
        mix = voice + music * (1 - 0.45 * talk) + effects * 0.26 * (1 - 0.5 * talk)
        under = (music * (1 - 0.45 * talk) + effects * 0.26 * (1 - 0.5 * talk))[:, talk > 0.8]
        print(f"the voice is {20 * np.log10(rms(voice[talk > 0.8]) / rms(under)):.1f} dB louder than everything under it")
    mix *= np.minimum(1, (length - np.arange(length)) / (0.8 * R))
    mix = np.tanh(mix * 1.25)
    mix *= 0.89 / np.abs(mix).max()
    with wave.open(str(work / "sound.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((mix.T * 32767).astype("<i2").tobytes())
    print(f"sound: {length / R:.1f} seconds, {len(plan['sounds'])} effects, average {20 * np.log10(rms(mix)):.1f} dB")


if __name__ == "__main__":
    main()
