# v58 角色编辑材质/描边修复报告

日期：2026-12-11

## 产物

```text
文件：KoikatsuSunshine_arm64_zh_static_v58.apk
大小：165244972 bytes
SHA256：a4430a334493091cf155d584ecbfc0498682aa4e790e2baad83c4080d47adc35
versionCode：61
```

下载：http://85.190.107.43:8000/KoikatsuSunshine_arm64_zh_static_v58.apk

## 相对 v57 的修复

- 给服装、头发、皮肤加回原版的第一 Pass：`Cull Front` 法线外扩描边，
  `Blend Off / ZWrite On`，颜色取全局 `_LineColorG`，宽度取 `_linewidthG`。
- 皮肤 `_MainTex` 已是 `create_skinface/create_skinbody` 烘焙结果，不再额外乘
  `_Color`，避免整张脸二次染色变暗。
- 顶点输入补 `COLOR`；嘴/腮红叠加 UV 按原版使用 `uv1 * color.x`、
  `uv2 * color.b`，并恢复胸部/乳头 `_nip`/`_nipsize` UV 缩放。
- `_DetailMask`/`_HairGloss` 缺失时不再按黑色采样压暗整个材质；由
  `_DetailMaskOn`/`_HairGlossOn` 控制。
- 恢复固定混合模式（头发/透明衣服 SrcAlpha，皮肤/不透明衣服 Off），
  避免 `_SrcBlend` 缺省导致头发变不透明盖住脸。
- 保留 v57 的 `create_topN` 颜色合成、`create_skinface` 唇/腮红 UV、脸部件
  alpha 裁切和 SkinnedMeshRenderer 包围盒修复。

## 验证

```text
KKS ARM64 IL2CPP result: Succeeded size=832028565 errors=90
Shader error / error CS: 0
KKS_INPUT_LOCALIZATION_SELFTEST_OK
untranslated findings: 0
```

验证边界同 v57：不使用 adb；x86_64 模拟器 ARM 转译在 `GameSetup.Setup` 内
`libunity.so` SIGSEGV，无法完成设备端截图，真机 arm64 安装验收。

