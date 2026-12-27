"""Puts the pictures of make_video.js and the sound of sound.py into one AVI file, which Windows then turns into an MP4.

AVI is an old and simple format: a header, then one JPEG picture and its piece of sound for every frame.
    python electricity/video/join.py <work folder>
"""
import json
import struct
import sys
import wave
from pathlib import Path

RATE = 48000            # sound values per second
SIZE = (1920, 1080)


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def write_avi(out, pictures, sound, fps):
    (w, h), n, block, per = SIZE, len(pictures), 4, RATE // fps * 4
    biggest = max(p.stat().st_size for p in set(pictures))
    listing = lambda kind, data: chunk(b"LIST", kind + data)
    main = struct.pack("<14I", 1000000 // fps, biggest * fps, 0, 0x110, n, 0, 2, biggest, w, h, 0, 0, 0, 0)
    video = struct.pack("<4s4sIHHIIIIIIII4H", b"vids", b"MJPG", 0, 0, 0, 0, 1, fps, 0, n, biggest, 0xFFFFFFFF, 0, 0, 0, w, h)
    picture = struct.pack("<IiiHH4sIiiII", 40, w, h, 1, 24, b"MJPG", w * h * 3, 0, 0, 0, 0)
    audio = struct.pack("<4s4sIHHIIIIIIII4H", b"auds", b"\0\0\0\0", 0, 0, 0, 0, block, RATE * block, 0, len(sound) // block, per, 0xFFFFFFFF, block, 0, 0, 0, 0)
    wav = struct.pack("<HHIIHH", 1, 2, RATE, RATE * block, block, 16)
    head = listing(b"hdrl", chunk(b"avih", main) + listing(b"strl", chunk(b"strh", video) + chunk(b"strf", picture))
                   + listing(b"strl", chunk(b"strh", audio) + chunk(b"strf", wav)))
    index = []
    with open(out, "wb") as f:
        f.write(b"RIFF\0\0\0\0AVI " + head)
        start = f.tell()
        f.write(b"LIST\0\0\0\0movi")
        for i, p in enumerate(pictures):
            for tag, data in ((b"00dc", p.read_bytes()), (b"01wb", sound[i * per:(i + 1) * per])):
                if data:
                    index.append(struct.pack("<4sIII", tag, 0x10, f.tell() - start - 8, len(data)))
                    f.write(chunk(tag, data))
        end = f.tell()
        f.write(chunk(b"idx1", b"".join(index)))
        total = f.tell()
        if total >= 2 ** 32:
            sys.exit("The AVI file is over 4 GB, which this simple format does not allow. Use a lower JPEG quality in make_video.js.")
        for place, size in ((start + 4, end - start - 8), (4, total - 8)):      # the sizes are known only now
            f.seek(place)
            f.write(struct.pack("<I", size))
    print(f"{n} pictures and {len(sound) / block / RATE:.1f} seconds of sound, {total / 1e6:.0f} MB before Windows makes it smaller")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    with wave.open(str(folder / "sound.wav")) as w:
        sound = w.readframes(w.getnframes())
    write_avi(folder / "video.avi", [folder / f"f{i}.jpg" for i in range(round(plan["seconds"] * plan["fps"]))], sound, plan["fps"])
