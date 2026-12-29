"""Boots a dedicated server with TerraBlender and BOP, then checks where BOP biomes can generate."""
import json, os, re, signal, socket, struct, subprocess, sys, time, urllib.parse, urllib.request

RUN = "run"
LOG = "smoke-server.log"
UA = {"User-Agent": "alengaa/highlands smoke test"}
BOP = ["lavender_field", "redwood_forest", "maple_woods", "coniferous_forest", "bayou", "lush_desert"]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def download(slug):
    query = urllib.parse.urlencode({"loaders": '["neoforge"]', "game_versions": '["1.21.1"]'})
    versions = json.loads(get(f"https://api.modrinth.com/v2/project/{slug}/version?{query}"))
    newest = max(versions, key=lambda v: v["date_published"])
    file = next((f for f in newest["files"] if f["primary"]), newest["files"][0])
    with open(os.path.join(RUN, "mods", file["filename"]), "wb") as out:
        out.write(get(file["url"]))
    print("mod:", file["filename"])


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


def main():
    os.makedirs(os.path.join(RUN, "mods"), exist_ok=True)
    for slug in ("terrablender", "glitchcore", "biomes-o-plenty"):
        download(slug)
    with open(os.path.join(RUN, "eula.txt"), "w") as f:
        f.write("eula=true\n")
    with open(os.path.join(RUN, "server.properties"), "w") as f:
        f.write("enable-rcon=true\nrcon.password=smoke\nrcon.port=25575\n"
                "level-seed=12345\nonline-mode=false\nmax-tick-time=-1\n")

    log = open(LOG, "w")
    server = subprocess.Popen(["./gradlew", "runServer", "--no-daemon"], stdout=log,
                              stderr=subprocess.STDOUT, start_new_session=True)
    failures = []
    try:
        deadline = time.time() + 900
        while "Done (" not in open(LOG, errors="replace").read():
            if server.poll() is not None or time.time() > deadline:
                raise RuntimeError("server did not finish starting")
            time.sleep(5)

        with socket.create_connection(("127.0.0.1", 25575), timeout=600) as rcon:
            packet(rcon, 3, "smoke")

            def locate(dimension, biome):
                out = packet(rcon, 2, f"execute in {dimension} run locate biome {biome}")
                print(f"{dimension} {biome} -> {out}")
                return "The nearest" in out

            def check(ok, message):
                print(("PASS " if ok else "FAIL ") + message)
                if not ok:
                    failures.append(message)

            found = [b for b in BOP if locate("highlands:highlands", "biomesoplenty:" + b)]
            check(bool(found), "BOP biomes exist in Highlands")
            leaked = [b for b in BOP if locate("minecraft:overworld", "biomesoplenty:" + b)]
            check(not leaked, f"no BOP biomes in the Overworld {leaked}")
            check(not locate("minecraft:the_nether", "biomesoplenty:crystalline_chasm"),
                  "no BOP biomes in the Nether")
            check(locate("minecraft:the_end", "minecraft:small_end_islands"),
                  "small End islands still generate")
            print(packet(rcon, 2, "execute in highlands:highlands run forceload add 0 0 63 63"))
            time.sleep(30)
            packet(rcon, 2, "stop")
        server.wait(timeout=180)

        text = open(LOG, errors="replace").read()
        stems = set(re.findall(r"Initialized TerraBlender biomes for level stem (\S+)", text))
        print("TerraBlender initialised:", stems)
        if stems != {"highlands:highlands"}:
            failures.append(f"TerraBlender initialised {stems}")
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGKILL)
        log.close()

    if failures:
        sys.exit("FAILED: " + "; ".join(failures))


main()
