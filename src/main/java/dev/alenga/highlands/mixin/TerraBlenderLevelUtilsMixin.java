package dev.alenga.highlands.mixin;

import dev.alenga.highlands.Highlands;
import net.minecraft.core.Holder;
import net.minecraft.core.RegistryAccess;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.biome.TheEndBiomeSource;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.dimension.DimensionType;
import net.minecraft.world.level.dimension.LevelStem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import terrablender.api.RegionType;

@Mixin(targets = "terrablender.util.LevelUtils", remap = false)
public abstract class TerraBlenderLevelUtilsMixin {
    /** Only our dimension receives modded biome regions. */
    @Inject(method = "getRegionTypeForDimension", at = @At("HEAD"), cancellable = true)
    private static void highlands$onlyOurDimension(Holder<DimensionType> type,
                                                   CallbackInfoReturnable<RegionType> cir) {
        cir.setReturnValue(type.is(Highlands.DIMENSION_TYPE) ? RegionType.OVERWORLD : null);
    }

    /** TerraBlender takes over the End regardless of dimension tags, so skip it there. */
    @ModifyVariable(method = "initializeBiomes", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private static long highlands$ownSeed(long seed, RegistryAccess registries, Holder<DimensionType> type) {
        return type.is(Highlands.DIMENSION_TYPE) ? Highlands.seed(seed) : seed;
    }

    @Inject(method = "initializeBiomes", at = @At("HEAD"), cancellable = true)
    private static void highlands$leaveTheEndAlone(RegistryAccess registries, Holder<DimensionType> type,
                                                   ResourceKey<LevelStem> stem, ChunkGenerator generator,
                                                   long seed, CallbackInfo ci) {
        Highlands.markIsolationActive();
        if (generator.getBiomeSource() instanceof TheEndBiomeSource) {
            ci.cancel();
        }
    }
}
