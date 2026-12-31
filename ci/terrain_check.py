"""Highlands must have the same ground height as the real Tectonic mod, on the same seed."""
import os, re, sys, time

from smoke_test import RUN, download, packet, session

# Spread far apart, to cross oceans, plains and mountain ranges.
POINTS = [(x, z) for x in range(-4500, 4501, 1000) for z in range(-4500, 4501, 1000)]


def properties(seed):
    with open(os.path.join(RUN, "server.properties"), "w") as f:
        f.write("enable-rcon=true\nrcon.password=smoke\nrcon.port=25575\n"
                f"level-seed={seed}\nonline-mode=false\nmax-tick-time=-1\n")


def measure(rcon, dimension):
    for x, z in POINTS:
        packet(rcon, 2, f"execute in {dimension} run forceload add {x} {z}")
    time.sleep(90)
    heights = []
    for x, z in POINTS:
        packet(rcon, 2, f"execute in {dimension} positioned {x} 0 {z} positioned over ocean_floor "
                        'run summon minecraft:marker ~ ~ ~ {Tags:["probe"]}')
        out = packet(rcon, 2, "data get entity @e[tag=probe,limit=1] Pos[1]")
        found = re.search(r"data: (-?[\d.]+)d", out)
        heights.append(int(float(found[1])) if found else None)
        packet(rcon, 2, "kill @e[tag=probe]")
    packet(rcon, 2, f"execute in {dimension} run forceload remove all")
    print(f"HEIGHT {dimension}: {heights}", flush=True)
    return heights


def main():
    os.makedirs(os.path.join(RUN, "mods"), exist_ok=True)
    with open(os.path.join(RUN, "eula.txt"), "w") as f:
        f.write("eula=true\n")
    ours, seed = [], []

    def highlands(rcon):
        seed.append(re.search(r"\[(-?\d+)\]", packet(rcon, 2, "execute in highlands:highlands run seed"))[1])
        ours.extend(measure(rcon, "highlands:highlands"))

    for slug in ("terrablender", "glitchcore"):
        download(slug)
    properties(12345)
    session(highlands)

    for jar in os.listdir(os.path.join(RUN, "mods")):
        os.remove(os.path.join(RUN, "mods", jar))
    download("tectonic")
    properties(seed[0])
    theirs = []
    os.rename("src/main", "main.aside")
    try:
        session(lambda rcon: theirs.extend(measure(rcon, "minecraft:overworld")), "-Pbaseline")
    finally:
        os.rename("main.aside", "src/main")

    pairs = [(point, a, b) for point, a, b in zip(POINTS, ours, theirs)]
    for point, a, b in pairs:
        print(f"HEIGHT {point}: highlands {a} tectonic {b}")
    measured = [(a, b) for _, a, b in pairs if a is not None and b is not None]
    close = sum(abs(a - b) <= 4 for a, b in measured)
    print(f"HEIGHT highest: highlands {max(a for a, _ in measured)} tectonic {max(b for _, b in measured)}")
    print(f"HEIGHT {close} of {len(measured)} points within 4 blocks")
    if len(measured) < 90 or close < 0.9 * len(measured):
        sys.exit("FAILED: Highlands terrain does not match Tectonic")


main()
