package dev.alenga.highlands;

import java.util.List;
import java.util.Set;
import terrablender.api.Region;

/**
 * Hides our biome mod's TerraBlender regions while any dimension other than Highlands is set up.
 * Other mods' regions stay, with the same indices they would have if our biome mod were absent.
 */
public final class Isolation {
    private static final Set<String> HIGHLANDS_ONLY = Set.of("biomesoplenty");
    private static final ThreadLocal<Boolean> HIDING = ThreadLocal.withInitial(() -> false);

    private Isolation() {
    }

    public static void setHiding(boolean hiding) {
        HIDING.set(hiding);
    }

    public static boolean hiding() {
        return HIDING.get();
    }

    public static List<Region> visible(List<Region> regions) {
        return regions.stream()
                .filter(region -> !HIGHLANDS_ONLY.contains(region.getName().getNamespace()))
                .toList();
    }
}
