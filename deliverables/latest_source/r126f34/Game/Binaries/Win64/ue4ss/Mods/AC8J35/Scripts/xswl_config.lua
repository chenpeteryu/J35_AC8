-- XSWL 可收放 EML 发射器 · 配置
-- 所有长度单位为厘米，旋转为 UE Rotator（Pitch/Yaw/Roll，度）。
-- 本文件不依赖 PW-Mk.I 的 Lua 运行时；由主工程注入共享舱门接口。
return {
    -- 武器身份。XSWL 占用 J-35 的第 3 个专武槽（原 EML 槽）。
    weaponId = 114,
    externalFireFx = true,
    enumName = 'WID_xswl',
    rowKey = 'XSWL',
    weaponStringId = 'xswl',
    classNames = {
        BP_XSWL_C = true,
    },

    -- 发射器外观：优先使用游戏原版 EML 网格。
    -- 该资产由游戏本体提供，运行时不复制、不 Cook。
    meshPath = '/Game/Vehicles/Weapons/w_eml_x0/Model/SM_w_eml_x0.SM_w_eml_x0',
    meshFallbackPath = '/Game/Vehicles/Weapons/w_eml_x0/Model/SM_w_eml_x0',
    muzzleOffsetCm = { X = 360, Y = 0, Z = 0 },   -- 网格局部：原点在尾端，+X 为炮口
    meshScale = 0.5,
    meshYawDeg = 0,                                -- 若原版网格轴向不同，在这里校正

    -- 收纳/展开姿态：机身组件空间（PlaneBodyMesh 局部，单位 cm）。
    -- 收纳时滑轨整体位于弹舱内；展开时下移 55 cm 并前移 10 cm。
    stowed = { X = 18, Y = 0, Z = -62 },
    deployed = { X = 28, Y = 0, Z = -117 },
    stowedRotation = { Pitch = 0, Yaw = 0, Roll = 0 },
    deployedRotation = { Pitch = -3, Yaw = 0, Roll = 0 },

    -- 与 J-35 现有舱门同步：门全开后伸出；切走后先收妥再释放门请求。
    deploySeconds = 0.45,
    retractSeconds = 0.38,
    doorOpenThreshold = 0.995,   -- readBayFraction 达到该值才开始伸出
    doorCloseDelay = 0.02,       -- 收妥后到释放门请求的缓冲

    -- Stock game muzzle flash. The stock EML class produces its native shot effects.
    fireFx = '/Game/VFX/Mission/Mission010/GR036/MainCannon/NS_emlbMazzle001.NS_emlbMazzle001',
    fireFxSeconds = 0.22,
    fireFxScale = 1.0,

    -- 调试日志前缀；设为 nil 关闭。
    logPrefix = '[AC8XSWL]',
}
