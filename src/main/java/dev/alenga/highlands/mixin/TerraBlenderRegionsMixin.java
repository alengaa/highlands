package dev.alenga.highlands.mixin;

import dev.alenga.highlands.Isolation;
import java.util.List;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import terrablender.api.Region;
import terrablender.api.RegionType;
import terrablender.api.Regions;

@Mixin(value = Regions.class, remap = false)
public abstract class TerraBlenderRegionsMixin {
    @Inject(method = "get", at = @At("RETURN"), cancellable = true)
    private static void highlands$filter(RegionType type, CallbackInfoReturnable<List<Region>> cir) {
        if (Isolation.hiding()) cir.setReturnValue(Isolation.visible(cir.getReturnValue()));
    }

    @Inject(method = "getCount", at = @At("HEAD"), cancellable = true)
    private static void highlands$count(RegionType type, CallbackInfoReturnable<Integer> cir) {
        if (Isolation.hiding()) cir.setReturnValue(Regions.get(type).size());
    }

    @Inject(method = "getIndex", at = @At("HEAD"), cancellable = true)
    private static void highlands$index(RegionType type, ResourceLocation name, CallbackInfoReturnable<Integer> cir) {
        if (!Isolation.hiding()) return;
        List<Region> regions = Regions.get(type);
        for (int i = 0; i < regions.size(); i++) {
            if (regions.get(i).getName().equals(name)) {
                cir.setReturnValue(i);
                return;
            }
        }
    }
}
