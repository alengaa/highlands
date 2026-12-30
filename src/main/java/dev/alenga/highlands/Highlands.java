package dev.alenga.highlands;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.dimension.DimensionType;
import net.minecraft.world.level.levelgen.RandomSupport;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.level.LevelEvent;

@Mod(Highlands.MOD_ID)
public class Highlands {
    public static final String MOD_ID = "highlands";

    public static final ResourceKey<DimensionType> DIMENSION_TYPE = ResourceKey.create(
            Registries.DIMENSION_TYPE, ResourceLocation.fromNamespaceAndPath(MOD_ID, MOD_ID));

    /** Set by the mixin. Stays false if a TerraBlender update stops calling the hooked method. */
    private static volatile boolean isolationActive;

    public static final ResourceKey<Level> LEVEL = ResourceKey.create(
            Registries.DIMENSION, ResourceLocation.fromNamespaceAndPath(MOD_ID, MOD_ID));

    /** Highlands' seed: fixed for a given world, unrelated to the Overworld's terrain. */
    public static long seed(long worldSeed) {
        return RandomSupport.mixStafford13(worldSeed ^ 0x486967686C616E64L);
    }

    public Highlands() {
        NeoForge.EVENT_BUS.addListener(Highlands::onLevelLoad);
    }

    public static void markIsolationActive() {
        isolationActive = true;
    }

    /** Stops the server before any chunk is generated without isolation. */
    private static void onLevelLoad(LevelEvent.Load event) {
        if (!event.getLevel().isClientSide() && !isolationActive) {
            throw new IllegalStateException("Highlands: the TerraBlender hooks did not run. "
                    + "Refusing to start, to protect existing worlds. Check the TerraBlender version.");
        }
    }
}
