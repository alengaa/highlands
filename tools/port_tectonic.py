"""Copies Tectonic's terrain (MIT, by Apollo) into the highlands namespace with its default config baked in.

Usage: python3 -I tools/port_tectonic.py <path to a Tectonic checkout>
Tectonic's own mod is not needed at runtime. Its underground river decorations are not copied.
"""
import glob, json, os, shutil, sys

PACK = os.path.join(sys.argv[1], "src/common/main/resources/resourcepacks/tectonic")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src/main/resources/data/highlands/worldgen")

# Tectonic's default settings (ConfigState.getValue and getNoiseState). Unlisted keys are 0, as there.
# Changed on purpose: max_y 320 -> 640 and vertical_scale 1.125 -> 2.5 (raises land, not the sea floor).
CONSTANTS = {
    "vertical_scale": 2.5, "elevation_boost": 0, "min_y": -64, "max_y": 640, "lava_tunnels": 1,
    "ocean_offset": -0.8, "alternate_erosion_scale": 1.0, "underground_rivers": -1,
    "flat_terrain_skew": 0.1, "rolling_hills": 1, "jungle_pillars": 1,
    "ocean_depth": -0.22, "deep_ocean_depth": -0.45, "depth_cutoff_start": 0.1, "depth_cutoff_size": 0.1,
    "cheese_enabled": 1, "cheese_additive": 0.27, "noodle_enabled": 1, "noodle_additive": -0.075,
}
NOISE_SCALES = {"continents": 0.13, "erosion": 0.25, "ridge": 0.25, "island": 0.11,
                "temperature": 0.25, "vegetation": 0.25}

# Source id -> (registry, source file). The mod overlay replaces base files, as it does in game.
files = {}
for root in (os.path.join(PACK, "data"), os.path.join(PACK, "overlay.mod/data")):
    for registry in ("density_function", "noise"):
        for namespace in ("tectonic", "minecraft"):
            base = os.path.join(root, namespace, "worldgen", registry)
            for path in glob.glob(base + "/**/*.json", recursive=True):
                name = os.path.relpath(path, base)[:-5].replace(os.sep, "/")
                # Tectonic's vanilla noise overrides are left out: they would affect the Overworld.
                if namespace == "minecraft" and registry == "noise":
                    continue
                files[(registry, f"{namespace}:{name}")] = path


def new_id(old):
    namespace, name = old.split(":", 1)
    if namespace == "tectonic":
        return f"highlands:tectonic/{name}"
    return "highlands:tectonic/router/" + name.removeprefix("overworld/noise_router/")


renames = {old: new_id(old) for _, old in files}


def number(node):
    """Evaluates a subtree that only depends on settings."""
    if isinstance(node, (int, float)):
        return node
    if isinstance(node, str):
        return number(convert(json.load(open(files[("density_function", node)]))))
    if node["type"] == "minecraft:constant":
        return node["argument"]
    if node["type"] == "minecraft:clamp":
        return min(max(number(node["input"]), node["min"]), node["max"])
    raise ValueError(f"not a constant: {node}")


def convert(node):
    if isinstance(node, list):
        return [convert(child) for child in node]
    if isinstance(node, str):
        return renames.get(node, node)
    if not isinstance(node, dict):
        return node
    kind = node.get("type", "")
    if kind == "tectonic:config_constant":
        return CONSTANTS.get(node["key"], 0)
    if kind == "tectonic:config_noise":
        noise = {"type": "minecraft:shifted_noise", "noise": convert(node["noise"]),
                 "shift_x": convert(node["shift_x"]), "shift_y": 0, "shift_z": convert(node["shift_z"]),
                 "xz_scale": NOISE_SCALES[node["key"]], "y_scale": 0}
        return noise
    if kind == "tectonic:config_clamp":
        low = {"type": "minecraft:max", "argument1": convert(node["input"]), "argument2": convert(node["min"])}
        return {"type": "minecraft:min", "argument1": low, "argument2": convert(node["max"])}
    if kind == "tectonic:invert":
        return 1.0 / number(convert(node["argument"]))
    if kind.startswith(("tectonic:", "lithostitched:")):
        raise ValueError(f"unhandled type {kind}")
    return {key: convert(value) for key, value in node.items()}


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as out:
        json.dump(data, out, indent=2)
        out.write("\n")


for registry in ("density_function", "noise"):
    shutil.rmtree(os.path.join(OUT, registry, "tectonic"), ignore_errors=True)
for (registry, old), path in sorted(files.items()):
    write(os.path.join(OUT, registry, renames[old].split(":", 1)[1] + ".json"), convert(json.load(open(path))))
settings = json.load(open(os.path.join(PACK, "data/minecraft/worldgen/noise_settings/overworld.json")))
# A field from newer game versions, pointing at a file 1.21.1 does not have.
settings["noise_router"].pop("preliminary_surface_level", None)
settings["noise"]["height"] = CONSTANTS["max_y"] - CONSTANTS["min_y"]
write(os.path.join(OUT, "noise_settings/highlands.json"), convert(settings))
print(f"wrote {len(files)} files and the noise settings")
