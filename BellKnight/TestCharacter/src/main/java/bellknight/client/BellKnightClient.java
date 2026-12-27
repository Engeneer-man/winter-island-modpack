package bellknight.client;

import bellknight.BellKnight;
import bellknight.BellKnightMod;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public final class BellKnightClient {
    public static void init(IEventBus bus) {
        bus.addListener(BellKnightClient::registerRenderers);
    }

    private static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        var type = BellKnightMod.KNIGHT.get();
        event.registerEntityRenderer(type, context -> new GeoEntityRenderer<BellKnight>(context, type));
        event.registerEntityRenderer(BellKnightMod.CANDLE.get(), CandleRenderer::new);
    }
}
