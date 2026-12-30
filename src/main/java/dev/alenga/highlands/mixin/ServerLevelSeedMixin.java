package dev.alenga.highlands.mixin;

import dev.alenga.highlands.Highlands;
import net.minecraft.server.level.ServerLevel;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Gives Highlands its own seed for terrain, biomes, features and structures. */
@Mixin(ServerLevel.class)
public abstract class ServerLevelSeedMixin {
    @Inject(method = "getSeed", at = @At("HEAD"), cancellable = true)
    private void highlands$ownSeed(CallbackInfoReturnable<Long> cir) {
        ServerLevel level = (ServerLevel) (Object) this;
        if (level.dimension().equals(Highlands.LEVEL)) {
            cir.setReturnValue(Highlands.seed(level.getServer().getWorldData().worldGenOptions().seed()));
        }
    }

    // The constructor hands the world seed straight to StructureCheck instead of calling getSeed().
    @ModifyArg(method = "<init>", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/levelgen/structure/StructureCheck;<init>(Lnet/minecraft/world/level/chunk/storage/ChunkScanAccess;Lnet/minecraft/core/RegistryAccess;Lnet/minecraft/world/level/levelgen/structure/templatesystem/StructureTemplateManager;Lnet/minecraft/resources/ResourceKey;Lnet/minecraft/world/level/chunk/ChunkGenerator;Lnet/minecraft/world/level/levelgen/RandomState;Lnet/minecraft/world/level/LevelHeightAccessor;Lnet/minecraft/world/level/biome/BiomeSource;JLcom/mojang/datafixers/DataFixer;)V"),
            index = 8)
    private long highlands$structureSeed(long worldSeed) {
        ServerLevel level = (ServerLevel) (Object) this;
        return level.dimension().equals(Highlands.LEVEL) ? Highlands.seed(worldSeed) : worldSeed;
    }
}
