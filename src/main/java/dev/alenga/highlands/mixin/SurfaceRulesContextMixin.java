package dev.alenga.highlands.mixin;

import java.util.function.Supplier;
import net.minecraft.core.Holder;
import net.minecraft.world.level.biome.Biome;
import net.neoforged.fml.ModList;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * ModernFix assumes it alone fills this field and casts it to its own class. Afterburner puts another
 * class there, which crashes world generation. Dropping a foreign value lets ModernFix make its own.
 * Priority is above ModernFix's (100) so this is applied to its replacement of updateY.
 */
@Mixin(targets = "net.minecraft.world.level.levelgen.SurfaceRules$Context", priority = 1100)
public abstract class SurfaceRulesContextMixin {
    @Shadow
    private Supplier<Holder<Biome>> biome;

    @Inject(method = "updateY", at = @At("HEAD"))
    private void highlands$dropForeignBiomeGetter(CallbackInfo ci) {
        if (biome != null && ModList.get().isLoaded("modernfix")
                && !biome.getClass().getName().equals("org.embeddedt.modernfix.world.gen.PositionalBiomeGetter")) {
            biome = null;
        }
    }
}
