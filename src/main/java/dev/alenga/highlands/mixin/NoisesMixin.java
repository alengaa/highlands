package dev.alenga.highlands.mixin;

import dev.alenga.highlands.Highlands;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.levelgen.Noises;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

/** Tectonic seeds its "parameter" noises like the vanilla noises of the same name; do the same for our copies. */
@Mixin(Noises.class)
public abstract class NoisesMixin {
    @ModifyArg(method = "instantiate", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/levelgen/PositionalRandomFactory;fromHashOf(Lnet/minecraft/resources/ResourceLocation;)Lnet/minecraft/util/RandomSource;"))
    private static ResourceLocation highlands$vanillaNoiseSeeds(ResourceLocation name) {
        String prefix = "tectonic/parameter/";
        if (name.getNamespace().equals(Highlands.MOD_ID) && name.getPath().startsWith(prefix)) {
            return ResourceLocation.withDefaultNamespace(name.getPath().substring(prefix.length()));
        }
        return name;
    }
}
