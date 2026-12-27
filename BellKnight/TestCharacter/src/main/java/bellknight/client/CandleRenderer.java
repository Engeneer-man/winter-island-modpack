package bellknight.client;

import bellknight.BellKnightMod;
import bellknight.CandleWarrior;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;
import software.bernie.geckolib.renderer.layer.BlockAndItemGeoLayer;

final class CandleRenderer extends GeoEntityRenderer<CandleWarrior> {
    private static ResourceLocation texture(String color) {
        return ResourceLocation.fromNamespaceAndPath(BellKnightMod.ID, "textures/entity/candle_warrior_" + color + ".png");
    }
    private static final ResourceLocation[] TEXTURES = {texture("blue"), texture("red"), texture("green")};

    CandleRenderer(EntityRendererProvider.Context context) {
        super(context, new DefaultedEntityGeoModel<CandleWarrior>(BellKnightMod.CANDLE.getId()) {
            @Override public ResourceLocation getTextureResource(CandleWarrior mob) {
                return TEXTURES[mob.variant()];
            }
        });
        shadowRadius = 0.32F;
        addRenderLayer(new AutoGlowingGeoLayer<>(this));
        addRenderLayer(new BlockAndItemGeoLayer<CandleWarrior>(this) {
            @Override protected ItemStack getStackForBone(GeoBone bone, CandleWarrior mob) {
                return "bipedHandRight".equals(bone.getName()) ? mob.getMainHandItem() : null;
            }

            @Override protected ItemDisplayContext getTransformTypeForStack(GeoBone bone, ItemStack stack, CandleWarrior mob) {
                return ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
            }

            @Override protected void renderStackForBone(PoseStack pose, GeoBone bone, ItemStack stack,
                    CandleWarrior mob, MultiBufferSource buffers, float tick, int light, int overlay) {
                if (stack.isEmpty()) return;
                // The fist has a fixed local rotation in addition to the animated hand pivot.
                pose.mulPose(Axis.ZP.rotationDegrees(-17));
                pose.mulPose(Axis.XP.rotationDegrees(-9));
                pose.mulPose(Axis.YP.rotationDegrees(90));
                String item = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
                if (item.equals("born_in_chaos_v1:soul_cutlass")) {
                    pose.scale(.77F, .77F, .77F);
                    pose.translate(.25/16, 1.4/16, -1.5/16);
                } else {
                    pose.scale(.9F, .9F, .9F);
                    pose.translate(0, 2.4/16, -0.75/16);
                }
                super.renderStackForBone(pose, bone, stack, mob, buffers, tick, light, overlay);
            }
        });
    }
}
