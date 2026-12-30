package dev.alenga.highlands.mixin;

import dev.alenga.highlands.Isolation;
import java.util.List;
import net.minecraft.core.RegistryAccess;
import net.minecraft.util.random.WeightedEntry;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import terrablender.api.Region;
import terrablender.api.RegionType;
import terrablender.api.Regions;

/** Region indices are looked up later, during generation, so each layer remembers its own list. */
@Mixin(targets = "terrablender.worldgen.noise.InitialLayer", remap = false)
public abstract class TerraBlenderInitialLayerMixin {
    @Unique
    private List<Region> highlands$regions;

    @Inject(method = "<init>", at = @At("RETURN"))
    private void highlands$remember(RegistryAccess registries, RegionType type, CallbackInfo ci) {
        if (Isolation.hiding()) highlands$regions = Regions.get(type);
    }

    @Inject(method = "getEntryIndex(Lnet/minecraft/util/random/WeightedEntry$Wrapper;)I", at = @At("HEAD"), cancellable = true)
    private void highlands$index(WeightedEntry.Wrapper<Region> entry, CallbackInfoReturnable<Integer> cir) {
        if (highlands$regions == null) return;
        for (int i = 0; i < highlands$regions.size(); i++) {
            if (highlands$regions.get(i).getName().equals(entry.data().getName())) {
                cir.setReturnValue(i);
                return;
            }
        }
    }
}
