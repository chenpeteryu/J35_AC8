-- AC8 NUKE · J-35 特殊武器配置（纯数据，不含逻辑）
-- NUKE = LACM 派生导弹：模型/飞行/制导/锁定/装填补齐，仅伤害与特效自定义。
-- 契约：E:\AceCombat Programs\J35_AC8\deliverables\特殊武器挂点与舱门联动接口.md
-- 特效来源：AC8-NUKE-FX-v0.1.1/nuke_fx_manifest.json
local M = {}

-- 1. 武器身份 ---------------------------------------------------------------
-- NUKE 是一枚**导弹**：模型、飞行、制导、锁定、装填全部沿用原版 LACM（AGM-158B, ID 17）；
-- 只有命中后的范围毁伤与爆点/染色特效是本包自定义的。
-- 交接基线：AC8-NUKE-Handoff-v0.1.0/latest_source/README.md
M.identity = {
    weaponId = 115,
    enumName = 'WID_nuke',
    rowKey = 'NUKE',
    stringId = 'nuke',
    displayName = 'NUKE',
    shortName = 'NUKE',
    -- 运行类：由 tools/build_bp_nuke.ps1 从原版 BP_plwp_lacm_a0 复制并改身份得到。
    -- 引擎内的导出/导入/组件与 LACM 逐字节一致，只把类默认对象里的武器 ID 字节 17 改成 115。
    className = 'BP_NUKE_C',
    classPackage = '/Game/Mods/AC8J35/Weapons/BP_NUKE',
    namespace = '/Game/Mods/AC8J35',
    -- 类默认对象里的 ELiveWeaponID 字节（见 staging/.../bp_bp_nuke_validation.json）。
    classWeaponIdByte = {
        export = 'Default__BP_NUKE_C',
        offset = 183,      -- 类默认对象内偏移
        uexpOffset = 346,  -- BP_NUKE.uexp 内绝对偏移
        from = 17,
        to = 115,
        note = 'XSWL 用同位置字节把 RGL 类改成 114；本包按 LACM 类默认布局推断，游戏内待核。',
    },
    -- 单字节 ID：0..255；已占用 10(EML) 24(SASM) 31(XSDB) 44(EMLT) 45(EMLB)
    -- 46..48(PWMkI) 114(XSWL)。115 为下一个空位。
}

-- 1b. LACM 供体（模型 / 飞行 / 锁定 / 装填的唯一来源） -----------------------
M.donor = {
    weaponKey = 'LACM',
    weaponId = 17,
    displayName = 'AGM-158B',
    -- 变体已定为 a0：四个变体只换"挂载外观模型组"，不改任何飞行/锁定/伤害数值；
    -- a0 是 a1/f0/r0 的父类，也是唯一带 SOC_VFX_Exp / SOC_VFX_Nozzle 插槽的骨架。
    -- 依据见 specs/lacm_variants.md。
    variant = 'a0',
    classPackage = '/Game/Blueprints/Weapons/MSL/Player/Lacm/BP_plwp_lacm_a0',
    className = 'BP_plwp_lacm_a0_C',
    variants = {
        { suffix = 'a0', package = '/Game/Blueprints/Weapons/MSL/Player/Lacm/BP_plwp_lacm_a0', role = 'parent / full wing-deploy rig + VFX sockets' },
        { suffix = 'a1', package = '/Game/Blueprints/Weapons/MSL/Player/Lacm/BP_plwp_lacm_a1', role = 'child / mesh-only variant (2 wings, no VFX sockets)' },
        { suffix = 'f0', package = '/Game/Blueprints/Weapons/MSL/Player/Lacm/BP_plwp_lacm_f0', role = 'child / mesh-only variant (2 wings + BN_Fins)' },
        { suffix = 'r0', package = '/Game/Blueprints/Weapons/MSL/Player/Lacm/BP_plwp_lacm_r0', role = 'child / mesh-only variant (payload identical to a1)' },
    },
    -- 继承项：飞行/制导/锁定/装填/挂架表现全部取自 DT_LiveWeapon 的 lacm 行，
    -- 本包不复制、不覆盖这些数值。
    inherited = {
        'SpeedMaximum', 'InitialSpeed', 'Acceleration', 'LifeTime', 'LoadTime',
        'LockonRange', 'LockonAngle', 'MaxHomingAngle', 'MaxRotationAngle',
        'HomingForesightAmount', 'HomingDelayFromStart', 'ReducedHomingDuration',
        'ReducedHomingRotationAngle', 'PotentialTargets', 'MaxLoadedCount',
        'bIsAntiShip', 'bShouldUseSeaSkimming', 'bShouldConformToTerrain',
    },
    -- 类本身带过来的、无需另配的资源（复制类时原样保留）。
    inheritedAssets = {
        audio = {
            'AKE_GEN_PLAYER_AMMO_AIR_SPWeapon_LACM_Pass_Play',
            'AKE_GEN_PLAYER_AMMO_ARMS_SPWeapon_LACM_Fly_Play',
            'AKE_GEN_PLAYER_AMMO_ARMS_SPWeapon_LACM_Fly_Stop',
            'AKE_GEN_PLAYER_ARMS_SPWeapon_LACM_Detach_Play',
            'AKE_GEN_PLAYER_ARMS_SPWeapon_LACM_Fire_Play',
        },
        impactNiagara = {
            'NS_LACMRM',
            'NS_airExplosionA_M',
            'NS_BombHitExplosion_L_VS',
            'NS_groundExplosionASmallSea_M',
            'NS_groundExplosionBomb_L_VS',
        },
        impactDecals = { 'MI_VFX_BuildDamageHole001', 'MI_DamageDecalGround001' },
        meshes = { 'SK_w_lacm_a0', 'SM_w_lacm_a0', 'SM_w_lacm_a0_Closed' },
        hud = { 'T_HUD_w_lacm_a0', 'T_HUD_w_lacm_a0_inside' },
        note = 'LACM 的发射/飞行/引爆音效与原生命中特效随类继承，NUKE 不需要另配音频。',
    },
    -- 覆盖项：原生伤害让位给 3 km 范围毁伤，避免同一次命中被结算两次。
    rowOverrides = {
        damage = 0,
        ExplosionRadius = 0,
        AreaOfEffectDamage = 0,
    },
    note = '若命中判定依赖 damage>0，把 rowOverrides.damage 改回 1；范围毁伤仍由 runtime 接管。',
}

-- 2. 载机与槽位 -------------------------------------------------------------
M.aircraft = {
    aircraftId = 935010,
    stringId = 'J350001_j35',
    slotIndex = 2,
    slotName = 'third special weapon / former XSDB slot',
    replacesWeaponId = 31,
    note = 'AC8 每架只有 3 个专武槽；NUKE 接管 XSDB 槽，XSWL(114) 与 SASM(24) 不动。' ..
        'DT_PlayerParameter_J350001_j35 的三字节专武列表由 [114, 24, 31] 改为 [114, 24, 115]。',
}

-- 3. 武器挂点配置（按挂点接口契约） -----------------------------------------
-- mode: movingRack / fixedDrop / external
-- visual  = 外观挂架与静置弹；release = 原生实际出弹点；stowed = 机身组件空间坐标(cm)
M.weapon = {
    projectileClass = 'BP_NUKE_C',
    bayMountSocket = 'SOC_Msl_01',
    mountedMeshScale = 0.75,
    -- LACM 是挂架发射的巡航导弹：沿用"随架下移再点火"的表现，因此用 movingRack。
    mode = 'movingRack',
    mounts = {
        {
            visual = { component = 'PlaneBodyMesh', socket = 'SOC_Swp_1001' },
            release = { component = 'PlaneBodyMesh', socket = 'SOC_Swp_1001' },
            -- 机身组件空间，单位 cm。取自 r26 实机采样日志（同一 SWP4 挂架的
            -- SOC_Swp_1001 分量坐标 83.16,-22.05,-11.64）；SOC_Swp_1002 为镜像 83.16,22.15,-11.64。
            stowed = { X = 83.16, Y = -22.05, Z = -11.64 },
            label = 'bay-rack-left',
        },
    },
    assemblyOffsetCm = { X = 0, Y = 0, Z = 0 },
    door = {
        mesh = '/Game/Mods/AC8J35/Bay/SK_J35_Bay',
        clip = '/Game/Mods/AC8J35/Bay/A_J35_Bay_Open',
        openSeconds = 0.14,
        closeSeconds = 0.18,
    },
    openGate = 0.99,          -- 舱门全开阈值
    postReleaseHoldS = 0.30,  -- 投放后维持开舱的时间
    -- 出弹变换由游戏在发射瞬间决定：movingRack 下导弹先随 SWP4 下移再点火。
    -- 适配层需回读 readReleaseTransform 并与本包 stowed 交叉核对（见 specs/j35_patches.md）。
    releaseNote = 'SWP4 挂架的 +10 cm 机身向上修正由 J-35 bay_visuals 负责，不在本包重复施加。',
}

-- 4. 特效绑定（数值全部来自 FX 包 manifest v0.1.1） --------------------------
M.fx = {
    blast = {
        package = '/Game/Mods/AC8NUKE/FX/P_NUKE_Blast',
        lifetimeS = 46.0,
        offsetCm = { X = 0, Y = 0, Z = 30 },   -- ImpactPoint + 30 cm Z
        scale = 1.0,
        worldAnchored = true,
    },
    decals = {
        scorch = { material = '/Game/Mods/AC8NUKE/Materials/MI_NUKE_ThermalScorch', halfWidthCm = 100000, lifeS = 285 },
        glow   = { material = '/Game/Mods/AC8NUKE/Materials/MI_NUKE_ThermalGlow',   halfWidthCm = 60000,  lifeS = 25 },
    },
    light = { offsetCm = { X = 0, Y = 0, Z = 5000 }, lifeS = 3.0, fadeS = 3.0, radiusCm = 5000, intensity = 1.5e5 },
    tint = {
        whiteTemp = 12285.7138671875,
        color = { 0.5572919845581055, 0.13180899620056152, 0.036997001618146896, 1.0 },
        priority = 100,
        bUnbound = true,
        inS = 0.12,
        holdS = 25.0,
        endS = 30.0,
    },
    flash = { color = { 1, 1, 1, 1 }, durationS = 2.8, nearCm = 600000, farCm = 1200000 },
    -- LACM 类自带 Wwise 音效事件（见 donor.inheritedAssets.audio），本包不再追加。
    audio = nil,
}

-- 5. 范围毁伤 ---------------------------------------------------------------
M.damage = {
    radiusCm = 300000,   -- 3 km
    delayS = 0.1,        -- 100 ms 服务循环
    windowS = 2.0,       -- 事件有效期
    maxEvents = 8,
    toMinHealth = true,  -- 压到 GetMinHealth，而非直接击杀
    excludeAllied = true,
    excludeInvincible = true,
}

-- 6. 注册 -------------------------------------------------------------------
M.registration = {
    tablePath = '/Game/Datatables/Information/DT_LiveWeapon',
    -- 预制单行 Cook 表（与 XSWL 的 DT_XSWL 同构）：优先取它，缺失时才回落到 lacm 行克隆。
    tableAsset = '/Game/Mods/AC8J35/Registration/DT_NUKE',
    mode = 'auto',               -- auto / tableOnly
    enumObject = '/Script/Live.ELiveWeaponID',
    enumInsertBefore = 'WID_MAX',
    donorRowKeys = { 'lacm', 'LACM' },
    rowOverrides = nil,          -- 见 M.donor.rowOverrides；由装配方传入
    -- 只迁移已确认属于 J-35 的 XSDB(31)；177 是通用"未知私有武器"占位，必须原样保留。
    placeholderPolicy = 'preserve',
    privateIdPlaceholder = 177,
    displayFields = {
        { 'WeaponName', 'NUKE' },
        { 'WeaponNameString', 'NUKE' },
        { 'WeaponDisplayName', 'NUKE' },
        { 'WeaponShortName', 'NUKE' },
        { 'WeaponShortNameString', 'NUKE' },
        { 'WeaponExplanation', 'Nuclear special weapon. 3 km area elimination with a 46 s blast effect.' },
        { 'WeaponDescription', 'Nuclear special weapon. 3 km area elimination with a 46 s blast effect.' },
        { 'HangarWeaponTypeName', 'HangarWeaponType_Name_Other' },
    },
    hudCacheOffset = '0x480',
    logPrefix = '[AC8NUKE reg]',
}

return M
