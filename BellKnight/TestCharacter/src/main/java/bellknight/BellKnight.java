package bellknight;

import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.PlayState;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

public final class BellKnight extends Monster implements GeoEntity {
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("walk");
    private static final RawAnimation RUN = RawAnimation.begin().thenLoop("run");
    private static final RawAnimation ATTACK = RawAnimation.begin().thenPlay("attack");
    private static final RawAnimation HURT = RawAnimation.begin().thenPlay("take_damage");
    private static final int TAKEOFF = 12, IMPACT = 18, RECOVERY = 28;
    private static final double REACH = 1.95;
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private int attackStarted = -100;

    public BellKnight(EntityType<? extends BellKnight> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes()
            .add(Attributes.MAX_HEALTH, 8.0)
            .add(Attributes.ATTACK_DAMAGE, 4.0)
            .add(Attributes.MOVEMENT_SPEED, 0.24)
            .add(Attributes.FOLLOW_RANGE, 16.0);
    }

    @Override protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new HammerGoal());
        goalSelector.addGoal(2, new WaterAvoidingRandomStrollGoal(this, 0.7));
        goalSelector.addGoal(3, new LookAtPlayerGoal(this, Player.class, 8.0F));
        goalSelector.addGoal(4, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    @Override public boolean isWithinMeleeAttackRange(LivingEntity victim) {
        return distanceToSqr(victim) <= REACH * REACH &&
            victim.getBoundingBox().maxY > getY() && victim.getY() < getBoundingBox().maxY;
    }

    // Let vanilla pathfinding approach the player. The server alone resolves the hit.
    private final class HammerGoal extends MeleeAttackGoal {
        private LivingEntity victim;
        private float yaw;

        HammerGoal() { super(BellKnight.this, 1.18, true); }

        @Override public boolean canContinueToUse() {
            return victim != null || super.canContinueToUse();
        }

        @Override protected void checkAndPerformAttack(LivingEntity target) {
            if (tickCount - attackStarted < RECOVERY + 4 || !onGround() || !canPerformAttack(target)) return;
            victim = target;
            attackStarted = tickCount;
            getNavigation().stop();
            faceVictim(true);
            triggerAnim("action", "attack");
        }

        private void faceVictim(boolean track) {
            if (track) {
                yaw = (float)(Mth.atan2(victim.getZ() - getZ(), victim.getX() - getX()) * 180.0 / Math.PI) - 90F;
            }
            setYRot(yaw);
            setYBodyRot(yaw);
            setYHeadRot(yaw);
        }

        @Override public void tick() {
            if (victim == null) {
                super.tick();
                return;
            }
            int elapsed = tickCount - attackStarted;
            getNavigation().stop();
            faceVictim(elapsed <= TAKEOFF && victim.isAlive() && victim.level() == level());
            if (elapsed == IMPACT && victim == getTarget() && victim.isAlive() && victim.level() == level()
                    && canAttack(victim) && isWithinMeleeAttackRange(victim) && hasLineOfSight(victim)) {
                // Lock the direction at takeoff. Stepping sideways or behind dodges the hammer.
                double dx = victim.getX() - getX(), dz = victim.getZ() - getZ();
                double angle = Math.toRadians(yaw);
                double forward = dz * Math.cos(angle) - dx * Math.sin(angle);
                double lateral = dx * Math.cos(angle) + dz * Math.sin(angle);
                // The hammer is part of the model. Apply its single contact directly through
                // the standard mob damage source, without starting an equipped weapon swing.
                if (forward > 0 && Math.abs(lateral) <= 0.5 + victim.getBbWidth() / 2) {
                    if (victim.hurt(damageSources().mobAttack(BellKnight.this),
                            (float)getAttributeValue(Attributes.ATTACK_DAMAGE))) setLastHurtMob(victim);
                }
            }
            if (elapsed >= RECOVERY) victim = null;
        }

        @Override public void stop() {
            victim = null;
            super.stop();
        }
    }

    @Override public boolean hurt(DamageSource source, float amount) {
        boolean damaged = super.hurt(source, amount);
        if (damaged && !level().isClientSide && isAlive() && tickCount - attackStarted >= RECOVERY)
            triggerAnim("action", "hurt");
        return damaged;
    }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<BellKnight>(this, "action", 0, state -> {
            if (isDeadOrDying()) return PlayState.STOP;
            return state.setAndContinue(state.isMoving() ? (isAggressive() ? RUN : WALK) : IDLE);
        }).triggerableAnim("attack", ATTACK).triggerableAnim("hurt", HURT));
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }
}
