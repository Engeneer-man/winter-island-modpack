package bellknight;

import bmc_re.better_mob_combat.api.MobCombatState;
import bmc_re.better_mob_combat.logic.MobCombatLogic;
import net.bettercombat.api.AttackHand;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.*;
import software.bernie.geckolib.util.GeckoLibUtil;

public final class CandleWarrior extends Monster implements GeoEntity {
    private static final ResourceLocation[] WEAPONS = {
        ResourceLocation.parse("born_in_chaos_v1:soul_cutlass"),
        ResourceLocation.parse("magistuarmory:iron_shortsword"),
        ResourceLocation.parse("magistuarmory:iron_katzbalger"),
        ResourceLocation.parse("magistuarmory:iron_stylet")
    };
    private static final EntityDataAccessor<Integer> VARIANT =
        SynchedEntityData.defineId(CandleWarrior.class, EntityDataSerializers.INT);
    // Upper bits = server ticks until contact at the start of the swing. Low two bits = clip.
    private static final EntityDataAccessor<Integer> SWING =
        SynchedEntityData.defineId(CandleWarrior.class, EntityDataSerializers.INT);
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("walk");
    private static final RawAnimation RUN = RawAnimation.begin().thenLoop("run");
    private static final RawAnimation HURT = RawAnimation.begin().thenPlay("take_damage");
    private static final RawAnimation[] STRIKES = {
        RawAnimation.begin().thenPlay("attack"),
        RawAnimation.begin().thenPlay("attack_2"),
        RawAnimation.begin().thenPlay("attack_3")
    };
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private int impactAt, finishAt;
    private AttackHand currentSwing;

    public CandleWarrior(EntityType<? extends CandleWarrior> type, Level level) {
        super(type, level);
        if (!level.isClientSide) {
            entityData.set(VARIANT, random.nextInt(3));
            setItemSlot(EquipmentSlot.MAINHAND, chooseWeapon());
            setDropChance(EquipmentSlot.MAINHAND, 0.0F);
        }
    }

    private ItemStack chooseWeapon() {
        int start = random.nextInt(WEAPONS.length);
        for (int i = 0; i < WEAPONS.length; i++) {
            var item = BuiltInRegistries.ITEM.getOptional(WEAPONS[(start+i) % WEAPONS.length]);
            if (item.isPresent()) return new ItemStack(item.get());
        }
        return new ItemStack(Items.IRON_SWORD);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes()
            .add(Attributes.MAX_HEALTH, 8)
            .add(Attributes.MOVEMENT_SPEED, 0.24)
            .add(Attributes.FOLLOW_RANGE, 16)
            .add(Attributes.ATTACK_DAMAGE, 1)
            .add(Attributes.ATTACK_SPEED, 4);
    }

    @Override protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new FencingGoal());
        goalSelector.addGoal(2, new WaterAvoidingRandomStrollGoal(this, 0.7));
        goalSelector.addGoal(3, new LookAtPlayerGoal(this, Player.class, 8));
        goalSelector.addGoal(4, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    private final class FencingGoal extends MeleeAttackGoal {
        FencingGoal() { super(CandleWarrior.this, 1.18, true); }

        @Override protected void checkAndPerformAttack(LivingEntity victim) {
            if (!MobCombatLogic.isEligible(CandleWarrior.this)) {
                super.checkAndPerformAttack(victim);
                return;
            }
            if (distanceToSqr(victim) > 16 || !hasLineOfSight(victim)) return;
            // Stabs have a narrow cone. Aiming at the player's eyes pitches a small mob's
            // weapon over the nearest face of the hitbox. Use BMC's tracing height instead.
            var origin = getEyePosition().subtract(0, getBbHeight() * .15 * getScale(), 0);
            var box = victim.getBoundingBox();
            double dx = Mth.clamp(origin.x, box.minX, box.maxX) - origin.x;
            double dz = Mth.clamp(origin.z, box.minZ, box.maxZ) - origin.z;
            double dy = Mth.clamp(origin.y, box.minY, box.maxY) - origin.y;
            double distance = Math.hypot(dx, dz);
            if (distance < .01) {
                dx = victim.getX() - getX();
                dz = victim.getZ() - getZ();
                distance = Math.hypot(dx, dz);
            }
            if (currentSwing == null) {
                float yaw = (float)Math.toDegrees(Math.atan2(-dx, dz));
                setYRot(yaw);
                setYHeadRot(yaw);
                setYBodyRot(yaw);
                setXRot((float)-Math.toDegrees(Math.atan2(dy, distance)));
            }
            var look = getLookAngle();
            getLookControl().setLookAt(getX()+look.x, getEyeY()+look.y, getZ()+look.z, 180, 180);
            // Only BMC determines cooldown, collision, combo step, and damage.
            if (!MobCombatLogic.isAttackBusy(CandleWarrior.this) && isWithinMeleeAttackRange(victim))
                MobCombatLogic.beginAttack(CandleWarrior.this, victim);
        }
    }

    @Override protected void defineSynchedData(SynchedEntityData.Builder data) {
        super.defineSynchedData(data);
        data.define(VARIANT, 0);
        data.define(SWING, 0);
    }
    public int variant() { return entityData.get(VARIANT); }
    @Override public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("Variant", variant());
    }
    @Override public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("Variant")) entityData.set(VARIANT, Mth.clamp(tag.getInt("Variant"), 0, 2));
    }

    private static int motion(AttackHand hand) {
        String move = hand.attack().animation();
        if (move.contains("stab") || move.contains("thrust")) return 2;
        return move.endsWith("_left") ? 1 : 0;
    }

    @Override public void tick() {
        if (level().isClientSide) {
            super.tick();
            return;
        }
        // MobCombatState is supplied by the BMC mixin on Mob.
        MobCombatState combat = (MobCombatState)(Object)this;
        var target = getTarget();
        if (combat.bmc$getPendingAttack() != null && (isNoAi() || target == null || !target.isAlive()
                || target.getId() != combat.bmc$getIntendedTargetId() || !canAttack(target))) {
            combat.bmc$setPendingAttack(null);
            combat.bmc$setWindupTicks(0);
            combat.bmc$setAttackStartDelayTicks(0);
            combat.bmc$setIntendedTargetId(-1);
        }
        super.tick();
        var pending = combat.bmc$getPendingAttack();
        int windup = combat.bmc$getWindupTicks();
        if (pending != null && pending != currentSwing && windup > 0) {
            currentSwing = pending;
            impactAt = tickCount + windup;
            finishAt = tickCount + 2 * windup;
            entityData.set(SWING, (windup << 2) | motion(pending));
        } else if (currentSwing != null && (tickCount >= finishAt || isDeadOrDying()
                || (pending == null && tickCount < impactAt)
                || !ItemStack.isSameItemSameComponents(getMainHandItem(), currentSwing.itemStack()))) {
            currentSwing = null;
            entityData.set(SWING, 0);
        }
    }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<CandleWarrior>(this, "action", 0, state -> {
            if (isDeadOrDying()) return PlayState.STOP;
            int swing = entityData.get(SWING);
            // All three authored clips contact on frame 8 of 16, before weapon speed scaling.
            state.getController().setAnimationSpeed(swing == 0 ? 1.0 : 8.0 / (swing >>> 2));
            if (swing != 0) return state.setAndContinue(STRIKES[swing & 3]);
            if (hurtTime > 3) return state.setAndContinue(HURT);
            return state.setAndContinue(state.isMoving() ? (isAggressive() ? RUN : WALK) : IDLE);
        }));
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }
}
