"""Measures the ground height in Highlands; the raised mountains must actually appear."""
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
    heights = []
    for slug in ("terrablender", "glitchcore"):
        download(slug)
    properties(12345)
    session(lambda rcon: heights.extend(measure(rcon, "highlands:highlands")))

    measured = [(height, point) for height, point in zip(heights, POINTS) if height is not None]
    print(f"HEIGHT highest (height, (x, z)): {sorted(measured, reverse=True)[:5]}")
    print(f"HEIGHT lowest: {min(measured)}")
    if len(measured) < 90 or max(measured)[0] <= 320:
        sys.exit("FAILED: no ground above the old 320 limit")


main()
