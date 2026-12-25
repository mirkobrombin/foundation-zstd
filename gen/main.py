"""Packs data with the zstd program in many ways and writes testdata/packed.bin and testdata/dictionary.bin.

An entry of packed.bin is the size of the packed data in four bytes, the lowest first, a byte that tells whether it needs
the dictionary, the SHA-256 of the data, and the packed data.
"""

import hashlib
import os
import random
import subprocess
import tempfile

random.seed(5)
WORDS = "the of and to in is that it was for on are with as his they at be this from have or by one had not but what all".split()


def text(size):
    out = []
    while sum(len(word) + 1 for word in out) < size:
        out.append(random.choice(WORDS) if random.random() < 0.8 else "%x" % random.randrange(1 << 24))
        if len(out) % 1000 == 0 and sum(len(word) + 1 for word in out) >= size:
            break
    return " ".join(out).encode()[:size]


def record(at):
    return ('{"id":%d,"name":"%s %s","city":"%s","active":%s,"score":%d}' % (
        at, random.choice(WORDS), random.choice(WORDS), random.choice(["Rome", "Paris", "Berlin"]), random.choice(["true", "false"]),
        random.randrange(1000))).encode()


def run(data, *options):
    return subprocess.run(["zstd", "-q", "-c", *options], input=data, stdout=subprocess.PIPE, check=True).stdout


SMOOTH = bytes(int(random.gauss(128, 12)) & 255 for _ in range(20000))
SAMPLES = {
    "empty": b"", "one": b"a", "short": b"hello hello hello hello", "same": b"x" * 300000, "text": text(3000), "long": text(140000),
    "noise": random.randbytes(5000), "smooth": SMOOTH, "mixed": text(9000) + random.randbytes(20000) + text(9000) + bytes(200000),
    "records": b"\n".join(record(at) for at in range(1500)), "far": text(60000) + random.randbytes(200) + text(60000)[:100] * 40,
    "counts": b"".join(at.to_bytes(3, "little") for at in range(6000)),
}
with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as place:
    for at in range(400):
        with open("%s/%d" % (place, at), "wb") as file:
            file.write(b"\n".join(record(random.randrange(9999)) for _ in range(3)))
    subprocess.run("zstd -q --train %s/* -o %s/dictionary --maxdict=4096" % (place, place), shell=True, check=True)
    with open(place + "/dictionary", "rb") as file:
        dictionary = file.read()
    out = []

    def add(data, packed, needs=0):
        out.append(len(packed).to_bytes(4, "little") + bytes([needs]) + hashlib.sha256(data).digest() + packed)

    for name, data in SAMPLES.items():
        for options in (["-1"], ["-3", "--no-check"], ["--ultra", "-22"], ["--fast=5"], ["-9", "--zstd=wlog=10"]):
            add(data, run(data, *options))
    add(SAMPLES["text"] * 2, run(SAMPLES["text"]) * 2)
    add(SAMPLES["text"], b"\x50\x2a\x4d\x18\x03\x00\x00\x00abc" + run(SAMPLES["text"]))
    for at in range(20):
        data = record(at)
        for level in ("-1", "-19"):
            add(data, run(data, level, "-D", place + "/dictionary"), 1)
with open("testdata/packed.bin", "wb") as file:
    file.write(b"".join(out))
with open("testdata/dictionary.bin", "wb") as file:
    file.write(dictionary)
print(len(out), "entries,", sum(map(len, out)), "bytes")
