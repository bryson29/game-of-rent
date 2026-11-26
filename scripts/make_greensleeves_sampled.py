"""Make assets/greensleeves.ogg with sampled instruments (handoff 06, step 5): the same arrangement as scripts/make_greensleeves.py (same
notes, same bass, same tempo of 0.30 seconds an eighth note), played by real instrument samples instead of a computer-made string sound.

  melody  nylon-string (classical) guitar; on the chorus a soft flute doubles it
  bass    harp
Sounds: the MuseScore_General SoundFont (MIT license; samples from FluidR3 by Frank Wen, Copyright (c) 2000-02; mono conversion by Michael
Cowgill, 2014-17; adaptation for MuseScore_General by S. Christian Collins, 2018-19). The SoundFont is NOT part of the repository: it is
about 40 MB and is used only here, at build time, by fluidsynth (the program that plays a SoundFont into a sound file). The site only
plays the finished .ogg.

Steps: write the notes as a MIDI file; fluidsynth renders it to a WAV; the stereo sound is mixed to mono, given a short fade at the
end so the loop is clean; macOS afconvert compresses it to Opus (inside a CAF file) and the Opus packets are copied unchanged into an
Ogg file (the same pipeline as make_greensleeves.py). (The earlier synthesized version, scripts/make_greensleeves.py, is no longer in assets/.)

  brew install fluid-synth        (once)
  .venv/bin/python -I -B scripts/make_greensleeves_sampled.py /path/to/MuseScore_General.sf3
"""
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C / "scripts"))
import make_greensleeves as G  # noqa: E402  (the notes, the bass chords and the Ogg writer)

OUT = C / "assets" / "greensleeves.ogg"
PPQ = 480                                     # ticks per quarter note
EIGHTH_TICKS = PPQ // 2                       # an eighth note
MICROS_PER_QUARTER = int(round(2 * G.EIGHTH * 1_000_000))      # 0.30 s an eighth = 0.60 s a quarter = 100 beats a minute
GUITAR, HARP, FLUTE = 24, 46, 73              # General MIDI programs: Acoustic Guitar (nylon), Orchestral Harp, Flute
MIDI = {"G#": 1}


def midi_note(name: str) -> int:
    """'A4', 'G#4' -> MIDI number (C4 = 60)."""
    letter, rest = name[0], name[1:]
    sharp = rest.startswith("#")
    octave = int(rest[1:] if sharp else rest)
    return 12 * (octave + 1) + G.NOTE[letter] + (1 if sharp else 0)


def vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def build_events():
    """(tick, kind, channel, note, velocity) for the whole arrangement: verse, chorus, verse."""
    ev = []
    t = 0
    sections = [(G.V, G.V_BARS, G.PICKUP, False), (G.CH, G.CH_BARS, 0, True), (G.V, G.V_BARS, G.PICKUP, False)]
    for melody, bars, pickup, flute in sections:
        start = t
        for i, (name, length) in enumerate(melody):
            n = midi_note(name)
            dur = int(length * EIGHTH_TICKS * 0.96)
            accent = 100 if (t - start - pickup * EIGHTH_TICKS) % (6 * EIGHTH_TICKS) == 0 else 88
            ev.append((t, "on", 0, n, accent))
            ev.append((t + dur, "off", 0, n, 0))
            if flute:
                ev.append((t, "on", 2, n, 58))
                ev.append((t + dur, "off", 2, n, 0))
            t += length * EIGHTH_TICKS
        bar1 = start + pickup * EIGHTH_TICKS
        for i, chord in enumerate(bars):
            root, ups = G.CHORDS[chord]
            for when, note, vel, ln in ((0, root, 78, 5), (3, ups[0], 52, 2.5), (4.5, ups[1], 46, 1.5)):
                n = midi_note(note)
                on = bar1 + int((6 * i + when) * EIGHTH_TICKS)
                ev.append((on, "on", 1, n, vel))
                ev.append((on + int(ln * EIGHTH_TICKS), "off", 1, n, 0))
    return ev, t


def write_midi(path: Path):
    ev, end = build_events()
    ev.sort(key=lambda e: (e[0], 0 if e[1] == "off" else 1))
    track = bytearray()
    track += vlq(0) + b"\xFF\x51\x03" + MICROS_PER_QUARTER.to_bytes(3, "big")
    for ch, prog in ((0, GUITAR), (1, HARP), (2, FLUTE)):
        track += vlq(0) + bytes([0xC0 | ch, prog])
    last = 0
    for tick, kind, ch, note, vel in ev:
        track += vlq(tick - last) + bytes([(0x90 if kind == "on" else 0x80) | ch, note, vel])
        last = tick
    tail = max(0, end + 6 * EIGHTH_TICKS - last)                    # a bar of silence after the last note lets the sound ring out
    track += vlq(tail) + b"\xFF\x2F\x00"
    path.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 0, 1, PPQ) + b"MTrk" + struct.pack(">I", len(track)) + bytes(track))
    return end * (MICROS_PER_QUARTER / PPQ) / 1e6                    # seconds of music


def render(sf: Path, tmp: Path) -> tuple:
    mid, wav = tmp / "greensleeves.mid", tmp / "fluid.wav"
    seconds = write_midi(mid)
    subprocess.run(["fluidsynth", "-ni", "-g", "0.9", "-r", "48000", "-F", str(wav), str(sf), str(mid)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(str(wav), "rb") as w:
        n, ch, rate = w.getnframes(), w.getnchannels(), w.getframerate()
        pcm = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    mono = pcm.reshape(-1, ch).mean(axis=1) if ch > 1 else pcm
    assert rate == 48000
    keep = int((seconds + 2.4) * rate)                                 # the notes, then 2.4 seconds of ring-out
    mono = mono[:keep]
    fade = int(0.8 * rate)
    mono[-fade:] *= np.linspace(1, 0, fade) ** 2                       # a smooth fade so the loop restarts without a click
    mono = mono / (np.max(np.abs(mono)) * 1.05)
    return mono, seconds


def main():
    sf = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if sf is None or not sf.exists():
        sys.exit("give the path of MuseScore_General.sf3 as the first argument")
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        audio, seconds = render(sf, tmp)
        wav, caf = tmp / "g.wav", tmp / "g.caf"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(48000)
            w.writeframes((audio * 32767).astype("<i2").tobytes())
        subprocess.run(["afconvert", str(wav), str(caf), "-f", "caff", "-d", "opus", "-b", "64000"], check=True)
        packets, priming, valid = G.read_caf_opus(caf.read_bytes())
    G.write_ogg_opus(packets, priming, valid, OUT)
    print(f"music {seconds:.1f} s; wrote {OUT.relative_to(C)}: {len(audio) / 48000:.1f} seconds, {OUT.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()
