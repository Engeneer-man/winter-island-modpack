package bellknight;

import bellknight.client.BellKnightClient;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(BellKnightMod.ID)
public final class BellKnightMod {
    public static final String ID = "bellknight";
    private static final DeferredRegister<EntityType<?>> TYPES =
        DeferredRegister.create(Registries.ENTITY_TYPE, ID);
    public static final DeferredHolder<EntityType<?>, EntityType<BellKnight>> KNIGHT =
        TYPES.register("bell_knight", id -> EntityType.Builder.<BellKnight>of(BellKnight::new, MobCategory.MONSTER)
            .sized(0.7F, 1.05F)
            .eyeHeight(0.64F)
            .build(id.toString()));
    public static final DeferredHolder<EntityType<?>, EntityType<CandleWarrior>> CANDLE =
        TYPES.register("candle_warrior", id -> EntityType.Builder.<CandleWarrior>of(CandleWarrior::new, MobCategory.MONSTER)
            .sized(0.52F, 1.125F)
            .eyeHeight(0.422F)
            .updateInterval(1)
            .build(id.toString()));

    public BellKnightMod(IEventBus modBus, Dist dist) {
        TYPES.register(modBus);
        modBus.addListener(BellKnightMod::registerAttributes);
        if (dist == Dist.CLIENT) BellKnightClient.init(modBus);
    }

    private static void registerAttributes(EntityAttributeCreationEvent event) {
        event.put(KNIGHT.get(), BellKnight.attributes().build());
        event.put(CANDLE.get(), CandleWarrior.attributes().build());
    }
}
