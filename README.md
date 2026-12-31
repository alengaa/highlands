# Highlands

NeoForge 1.21.1 mod: an exploration dimension (`highlands:highlands`) that keeps the Overworld, Nether and End unchanged.

## Status
Stage 1 (isolation). **Test only on a copy of the world.**

- TerraBlender biome regions apply only to the Highlands dimension.
- TerraBlender's End takeover is skipped.
- The server refuses to start if the hooks do not run.
- Terrain is still vanilla-shaped. Tectonic-style terrain and the blue portal come next.

## Server mods
TerraBlender (required), Biomes O' Plenty and GlitchCore. Highlands also works around a world generation crash between ModernFix and Afterburner. Highlands has its own seed, derived from the world seed. VanillaBackport keeps placing its Overworld biomes itself, without TerraBlender.

## Build
`./gradlew build` (JDK 21), or download the jar from the GitHub Actions run.

## Test on a world copy
1. Generate far chunks in all three vanilla dimensions without the new mods.
2. Do the same on a second copy with them, and compare.
3. Visit: `/execute in highlands:highlands run tp @s 0 200 0`

## Terrain

Highlands uses the terrain of [Tectonic](https://github.com/Apollounknowndev/tectonic) by Apollo (MIT, see `src/main/resources/LICENSE-Tectonic.txt`), converted by `tools/port_tectonic.py` from commit 34241bd. Do not install the Tectonic mod: it would change the Overworld.

Two settings differ from Tectonic's defaults: the height limit is 640 instead of 320, and land is raised with a vertical scale of 2.5.
