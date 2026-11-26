"""Make assets/greensleeves.ogg: an original arrangement of "Greensleeves" (traditional English tune, 16th century, public domain),
synthesized in code for this site (handoff 05, step 8).

The melody and a plucked bass are played by a Karplus-Strong string model (a short burst of noise that circulates through a
delay line and loses its high notes, which sounds like a plucked lute string). Verse, chorus, verse; about a minute, mono.
The sound is written as a 16-bit WAV in a temporary folder and compressed to Opus with afconvert, the converter that ships with
macOS, which can write Opus only inside a CAF file. This script then copies the Opus packets, unchanged, from the CAF file into an
Ogg file (the .ogg that browsers play). Nothing is added to requirements.txt, and the app only plays the finished file.

  .venv/bin/python -I -B scripts/make_greensleeves.py
"""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

C = Path(__file__).resolve().parent.parent
OUT = C / "output" / "greensleeves_synth.ogg"      # the earlier computer-made version; the site now plays the sampled one in assets/
SR = 48000
EIGHTH = 0.30                      # seconds; 6/8 time, about 66 dotted quarters a minute

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name: str) -> float:
    """'A4', 'G#4', 'F4' -> frequency in hertz (A4 = 440)."""
    letter, rest = name[0], name[1:]
    sharp = rest.startswith("#")
    octave = int(rest[1:] if sharp else rest)
    semis = NOTE[letter] + (1 if sharp else 0) + 12 * (octave - 4) - 9
    return 440.0 * 2 ** (semis / 12)


def pluck(freq: float, seconds: float, brightness: float = 0.5, decay: float = 0.9965, rng=None) -> np.ndarray:
    """Karplus-Strong: noise in a delay line of one period; each trip averages neighbours (loses highs) and fades."""
    rng = rng or np.random.default_rng(1)
    n = max(2, int(round(SR / freq)))
    burst = rng.uniform(-1, 1, n)
    burst = np.convolve(burst, np.ones(3) / 3, mode="same") if brightness < 0.6 else burst      # a softer, lute-like start
    total = int(seconds * SR)
    out = np.empty(total + n)
    cur = burst
    pos = 0
    while pos < total:
        out[pos:pos + n] = cur
        cur = decay * 0.5 * (cur + np.roll(cur, -1))
        pos += n
    out = out[:total]
    fade = min(len(out), int(0.05 * SR))
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


# melody: (note, length in eighths) in 6/8; "R" is a rest. Traditional tune, key of A minor.
V = [("A4", 2),
     ("C5", 2), ("D5", 1), ("E5", 2), ("F5", 1),
     ("E5", 2), ("D5", 1), ("B4", 2), ("G4", 1),
     ("A4", 2), ("B4", 1), ("C5", 2), ("A4", 1),
     ("A4", 2), ("G#4", 1), ("A4", 2), ("B4", 1),
     ("G#4", 2), ("E4", 1), ("E4", 2), ("A4", 1),
     ("C5", 2), ("D5", 1), ("E5", 2), ("F5", 1),
     ("E5", 2), ("D5", 1), ("B4", 2), ("G4", 1),
     ("A4", 2), ("B4", 1), ("C5", 2), ("B4", 1),
     ("A4", 2), ("G#4", 1), ("F4", 2), ("G#4", 1),
     ("A4", 6)]
CH = [("G5", 3), ("G5", 2), ("F5", 1),
      ("E5", 2), ("D5", 1), ("B4", 2), ("G4", 1),
      ("A4", 2), ("B4", 1), ("C5", 2), ("A4", 1),
      ("A4", 2), ("G#4", 1), ("A4", 2), ("B4", 1),
      ("G#4", 3), ("E4", 3),
      ("G5", 3), ("G5", 2), ("F5", 1),
      ("E5", 2), ("D5", 1), ("B4", 2), ("G4", 1),
      ("A4", 2), ("B4", 1), ("C5", 2), ("B4", 1),
      ("A4", 2), ("G#4", 1), ("F4", 2), ("G#4", 1),
      ("A4", 6)]
# bass chord of each bar (root note, two upper notes): verse = Am G Am E E Am G Am E Am, chorus = C G Am E E C G Am E Am
CHORDS = {"Am": ("A2", ("E3", "A3")), "G": ("G2", ("D3", "B3")), "C": ("C3", ("E3", "G3")), "E": ("E2", ("B2", "G#3"))}
V_BARS = ["Am", "G", "Am", "E", "E", "Am", "G", "Am", "E", "Am"]
CH_BARS = ["C", "G", "Am", "E", "E", "C", "G", "Am", "E", "Am"]
PICKUP = 2                          # the tune starts with a two-eighth pickup note


def render() -> np.ndarray:
    rng = np.random.default_rng(7)
    sections = [(V, V_BARS, PICKUP), (CH, CH_BARS, 0), (V, V_BARS, PICKUP)]          # verse, chorus, verse
    t = 0.0
    plucks = []                                      # (start second, note, seconds it rings, volume, brightness)
    for melody, bars, pickup in sections:
        start = t
        for name, length in melody:
            plucks.append((t, name, min(length * EIGHTH + 1.4, 3.2), 0.55, 0.5))
            t += length * EIGHTH
        bar1 = start + pickup * EIGHTH               # the first bar line comes after the pickup note
        for i, chord in enumerate(bars):             # the bass: the root on the first eighth of a bar, the upper notes on the fourth and fifth
            root, ups = CHORDS[chord]
            for when, note, vol, ln in ((0, root, 0.50, 2.6), (3, ups[0], 0.22, 1.4), (4.5, ups[1], 0.18, 1.4)):
                plucks.append((bar1 + (6 * i + when) * EIGHTH, note, ln, vol, 0.8))
    buf = np.zeros(int((t + 5) * SR))
    for at, name, ln, vol, bright in plucks:
        w = pluck(hz(name), ln, brightness=bright, decay=0.9965 if bright < 0.6 else 0.996, rng=rng)
        i = int(at * SR)
        buf[i:i + len(w)] += vol * w
    echo = buf.copy()                                # a little room: two soft echoes
    for delay, gain in ((0.19, 0.22), (0.37, 0.12)):
        d = int(delay * SR)
        echo[d:] += gain * buf[:-d]
    echo /= np.max(np.abs(echo)) * 1.08
    return echo[:int((t + 2.2) * SR)]


# ------------------------------------------------------------------ CAF (Opus packets) -> Ogg Opus
def read_caf_opus(data: bytes):
    """Return (list of Opus packets, pre-skip frames, valid frames) from a CAF file written by afconvert (mono, 960 frames a packet)."""
    assert data[:4] == b"caff"
    pos, chunks = 8, {}
    while pos < len(data):
        name = data[pos:pos + 4]
        size = int.from_bytes(data[pos + 4:pos + 12], "big", signed=True)
        if size < 0:                                   # a data chunk of unknown size runs to the end of the file
            size = len(data) - pos - 12
        chunks[name] = data[pos + 12:pos + 12 + size]
        pos += 12 + size
    pakt, audio = chunks[b"pakt"], chunks[b"data"][4:]  # the data chunk starts with a 4-byte edit count
    n_packets = int.from_bytes(pakt[0:8], "big")
    valid = int.from_bytes(pakt[8:16], "big")
    priming = int.from_bytes(pakt[16:20], "big")
    sizes, i = [], 24
    while len(sizes) < n_packets:                      # each size is a variable-length integer: 7 bits a byte, high bit = more follows
        v = 0
        while True:
            b = pakt[i]
            i += 1
            v = (v << 7) | (b & 0x7F)
            if not b & 0x80:
                break
        sizes.append(v)
    packets, at = [], 0
    for n in sizes:
        packets.append(audio[at:at + n])
        at += n
    return packets, priming, valid


def _crc_table():
    table = []
    for i in range(256):
        r = i << 24
        for _ in range(8):
            r = ((r << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if r & 0x80000000 else (r << 1) & 0xFFFFFFFF
        table.append(r)
    return table


_CRC = _crc_table()


def ogg_page(packets: list, granule: int, serial: int, seq: int, flags: int) -> bytes:
    lacing = []
    for p in packets:
        n = len(p)
        lacing += [255] * (n // 255) + [n % 255]
    assert len(lacing) <= 255
    head = b"OggS" + bytes([0, flags]) + granule.to_bytes(8, "little", signed=True) + serial.to_bytes(4, "little") + seq.to_bytes(4, "little")
    page = head + b"\0\0\0\0" + bytes([len(lacing)]) + bytes(lacing) + b"".join(packets)
    crc = 0
    for byte in page:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ _CRC[((crc >> 24) & 0xFF) ^ byte]
    return page[:22] + crc.to_bytes(4, "little") + page[26:]


def write_ogg_opus(packets: list, priming: int, valid: int, path: Path, rate: int = 48000, per_page: int = 50) -> None:
    serial = 0x474F5231
    head = b"OpusHead" + bytes([1, 1]) + priming.to_bytes(2, "little") + rate.to_bytes(4, "little") + (0).to_bytes(2, "little") + bytes([0])
    vendor = b"The Game of Rent"
    tags = b"OpusTags" + len(vendor).to_bytes(4, "little") + vendor + (0).to_bytes(4, "little")
    out = [ogg_page([head], 0, serial, 0, 0x02), ogg_page([tags], 0, serial, 1, 0)]
    seq, total = 2, len(packets)
    for start in range(0, total, per_page):
        chunk = packets[start:start + per_page]
        last = start + per_page >= total
        granule = priming + valid if last else priming + 960 * (start + len(chunk))
        out.append(ogg_page(chunk, granule, serial, seq, 0x04 if last else 0))
        seq += 1
    path.write_bytes(b"".join(out))


def main():
    audio = render()
    pcm = (audio * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav, caf = Path(tmp) / "greensleeves.wav", Path(tmp) / "greensleeves.caf"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        subprocess.run(["afconvert", str(wav), str(caf), "-f", "caff", "-d", "opus", "-b", "56000"], check=True)
        packets, priming, valid = read_caf_opus(caf.read_bytes())
    write_ogg_opus(packets, priming, valid, OUT)
    print(f"wrote {OUT.relative_to(C)}: {len(audio) / SR:.1f} seconds, {len(packets)} Opus packets, {OUT.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    sys.exit(main())
