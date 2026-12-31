"""Boots a dedicated server twice: the existing setup (VanillaBackport, no TerraBlender, no Highlands),
then with Highlands, TerraBlender and BOP added. Vanilla and VanillaBackport biomes must not move."""
import json, os, re, shutil, signal, socket, struct, subprocess, sys, time, urllib.parse, urllib.request

RUN = "run"
LOG = "smoke-server.log"
UA = {"User-Agent": "alengaa/highlands smoke test"}
BOP = ["lavender_field", "redwood_forest", "maple_woods", "coniferous_forest", "bayou", "lush_desert"]
UNCHANGED = {
    "minecraft:overworld": ["pale_garden", "dappled_forest", "plains", "forest", "desert", "taiga", "jungle", "savanna",
                            "swamp", "badlands", "snowy_plains", "cherry_grove", "dark_forest"],
    "minecraft:the_nether": ["nether_wastes", "crimson_forest", "warped_forest", "basalt_deltas", "soul_sand_valley"],
}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def download(slug, version=None):
    query = urllib.parse.urlencode({"loaders": '["neoforge"]', "game_versions": '["1.21.1"]'})
    versions = json.loads(get(f"https://api.modrinth.com/v2/project/{slug}/version?{query}"))
    if version:
        versions = [v for v in versions if any(version in f["filename"] for f in v["files"])]
    newest = max(versions, key=lambda v: v["date_published"])
    file = next((f for f in newest["files"] if f["primary"]), newest["files"][0])
    path = os.path.join(RUN, "mods", file["filename"])
    if os.path.exists(path):
        return
    with open(path, "wb") as out:
        out.write(get(file["url"]))
    print("mod:", file["filename"])
    for dependency in newest["dependencies"]:
        if dependency["dependency_type"] == "required" and dependency["project_id"]:
            download(dependency["project_id"])


def recv(sock, size):
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("rcon closed")
        data += chunk
    return data


def packet(sock, kind, body):
    payload = struct.pack("<ii", 1, kind) + body.encode() + b"\0\0"
    sock.sendall(struct.pack("<i", len(payload)) + payload)
    reply = recv(sock, struct.unpack("<i", recv(sock, 4))[0])
    request_id = struct.unpack("<i", reply[:4])[0]
    if request_id == -1:
        raise RuntimeError("rcon login refused")
    return reply[8:-2].decode(errors="replace")


def session(body, *gradle_args):
    """Starts a fresh world, runs body(rcon) and returns the server log."""
    shutil.rmtree(os.path.join(RUN, "world"), ignore_errors=True)
    log = open(LOG, "w")
    server = subprocess.Popen(["./gradlew", "runServer", "--no-daemon", *gradle_args], stdout=log,
                              stderr=subprocess.STDOUT, start_new_session=True)
    try:
        deadline = time.time() + 900
        while "Done (" not in open(LOG, errors="replace").read():
            if server.poll() is not None or time.time() > deadline:
                print(open(LOG, errors="replace").read()[-8000:])
                raise RuntimeError("server did not finish starting")
            time.sleep(5)
        with socket.create_connection(("127.0.0.1", 25575), timeout=600) as rcon:
            packet(rcon, 3, "smoke")
            body(rcon)
            packet(rcon, 2, "stop")
        server.wait(timeout=180)
        return open(LOG, errors="replace").read()
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGKILL)
        log.close()


def locate(rcon, dimension, biome):
    out = packet(rcon, 2, f"execute in {dimension} run locate biome {biome}")
    print(f"{dimension} {biome} -> {out}")
    return out


def survey(rcon):
    return {(d, b): locate(rcon, d, "minecraft:" + b) for d, biomes in UNCHANGED.items() for b in biomes}


def heights(rcon, dimension):
    """Prints surface heights around the nearest mountain peak biomes."""
    best = 0
    for biome in ("jagged_peaks", "frozen_peaks", "stony_peaks"):
        match = re.search(r"at \[(-?\d+), \S+ (-?\d+)\]", locate(rcon, dimension, "minecraft:" + biome))
        if not match:
            continue
        x, z = int(match[1]), int(match[2])
        packet(rcon, 2, f"execute in {dimension} run forceload add {x - 96} {z - 96} {x + 96} {z + 96}")
        time.sleep(45)
        found = []
        for dx in range(-96, 97, 32):
            for dz in range(-96, 97, 32):
                packet(rcon, 2, f"execute in {dimension} positioned {x + dx} 0 {z + dz} positioned over world_surface "
                                'run summon minecraft:marker ~ ~ ~ {Tags:["probe"]}')
                out = packet(rcon, 2, "data get entity @e[tag=probe,limit=1] Pos[1]")
                height = re.search(r"data: (-?[\d.]+)d", out)
                if height:
                    found.append(int(float(height[1])))
                packet(rcon, 2, "kill @e[tag=probe]")
        packet(rcon, 2, f"execute in {dimension} run forceload remove all")
        if found:
            print(f"HEIGHT {dimension} {biome} at {x} {z}: min {min(found)} max {max(found)} samples {len(found)}")
            best = max(best, max(found))
    print(f"HEIGHT {dimension} highest {best}")


def main():
    os.makedirs(os.path.join(RUN, "mods"), exist_ok=True)
    download("vanillabackport", "1.2.2")
    with open(os.path.join(RUN, "eula.txt"), "w") as f:
        f.write("eula=true\n")
    with open(os.path.join(RUN, "server.properties"), "w") as f:
        f.write("enable-rcon=true\nrcon.password=smoke\nrcon.port=25575\n"
                "level-seed=12345\nonline-mode=false\nmax-tick-time=-1\n")
    failures = []

    def check(ok, message):
        print(("PASS " if ok else "FAIL ") + message)
        if not ok:
            failures.append(message)

    print("--- baseline: no Highlands, TerraBlender or BOP")
    baseline = {}
    shutil.move("src/main", "main.aside")
    try:
        session(lambda rcon: baseline.update(survey(rcon)), "-Pbaseline")
    finally:
        shutil.move("main.aside", "src/main")
    check("The nearest" in baseline[("minecraft:overworld", "pale_garden")], "baseline has the pale garden")

    print("--- with Highlands, TerraBlender and BOP")
    for slug in ("terrablender", "glitchcore", "biomes-o-plenty"):
        download(slug)
    # This pair crashed Overworld generation on a player's machine.
    download("modernfix")
    download("afterburner", "0.3.17+1.21.1")

    def with_bop(rcon):
        def found(dimension, biome):
            return "The nearest" in locate(rcon, dimension, biome)

        for key, out in survey(rcon).items():
            # Drop the trailing timing so only the position is compared.
            strip = lambda text: re.sub(r"(\[-?\d+), -?\d+,|\(.*?away\)|\s*in \d+ ?ms", r"\1", text)
            check(strip(out) == strip(baseline[key]), f"unchanged: {key[0]} {key[1]}")
        world = packet(rcon, 2, "execute in minecraft:overworld run seed")
        ours = packet(rcon, 2, "execute in highlands:highlands run seed")
        check("12345" in world and "12345" not in ours, f"Highlands has its own seed ({world} / {ours})")
        check(any([found("highlands:highlands", "biomesoplenty:" + b) for b in BOP]),
              "BOP biomes exist in Highlands")
        leaked = [b for b in BOP if found("minecraft:overworld", "biomesoplenty:" + b)]
        check(not leaked, f"no BOP biomes in the Overworld {leaked}")
        check(not found("minecraft:the_nether", "biomesoplenty:crystalline_chasm"), "no BOP biomes in the Nether")
        check(found("minecraft:the_end", "minecraft:small_end_islands"), "small End islands still generate")
        heights(rcon, "highlands:highlands")
        heights(rcon, "minecraft:overworld")
        print(packet(rcon, 2, "execute in highlands:highlands run forceload add 0 0 63 63"))
        print(packet(rcon, 2, "execute in minecraft:overworld run forceload add 2000 2000 2127 2127"))
        time.sleep(60)

    text = session(with_bop)
    check("ClassCastException" not in text, "no crash between ModernFix and Afterburner")
    stems = set(re.findall(r"Initialized TerraBlender biomes for level stem (\S+)", text))
    print("TerraBlender initialised:", stems)
    check(stems == {"highlands:highlands"}, "TerraBlender initialised only Highlands")
    if failures:
        sys.exit("FAILED: " + "; ".join(failures))


main()
