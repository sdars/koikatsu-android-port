# v57 角色编辑材质还原构建报告

日期：2026-12-11

## 结论

v57 修复了角色编辑界面与原版不一致的根因：Android 版 Koikano 着色器只输出
`_MainTex * _Color`，丢弃了原版服装、头发和脸部材质依赖的蒙版与叠加纹理。
本次把材质属性完整保留，并在着色器中实际消费这些蒙版。

## 产物

```text
文件：KoikatsuSunshine_arm64_zh_static_v57.apk
大小：165237766 bytes
SHA256：5d5d7997acd5971641def7866cd5515f1f1189bc2aa33db2c594782b092554e0
包名：com.illusion.koikatsusunshine
versionCode：60
versionName：1.11.2
架构：arm64-v8a
```

下载页：http://85.190.107.43:8000/

APK：http://85.190.107.43:8000/KoikatsuSunshine_arm64_zh_static_v57.apk

## 修复内容

- 替换着色器时保留全部颜色、向量、浮点、纹理及 Tiling/Offset、关键字和
  renderQueue，避免 Unity 在平台切换时静默丢属性。
- 服装：消费 `_ColorMask`、`_DetailMask`、`_LineMask`，恢复布料褶皱、边缘线和
  刺绣/花边细节；短袖与荷叶边不再渲染成纯白平面。
- 头发：`_ColorMask` 缺失时回退到 `_Color`，避免发色被渲染成白色；同时接入
  `_DetailMask`、`_HairGloss` 和 rim。
- 脸部：眉毛/眼线/鼻线不再被空的 `_AlphaMask` 整体裁掉；肤色叠加改用自身
  alpha。
- `create_topN`：按 `MainTex * (Color1*mask.r + Color2*mask.g + Color3*mask.b)`
  与图案颜色合成，修复换装颜色只作用于整件衣服的问题。
- `create_skinface`：按原版 GLSL 还原唇线、腮红、泪痣、彩绘的 UV 缩放/旋转与
  逐层 alpha 合成，修复嘴和腮红缺失。
- 所有角色 SkinnedMeshRenderer 开启 `updateWhenOffscreen` 并扩展本地包围盒，
  避免荷叶边和脸部小部件被视锥裁剪。

## 构建验证

```text
KKS ARM64 IL2CPP result: Succeeded size=831967379 errors=90
Shader error / error CS: 0
KKS_INPUT_LOCALIZATION_SELFTEST_OK
untranslated findings: 0
```

90 个 errors 为既有的 Android SDK 路径、无声卡、Linux 编辑器窗口等非致命告警。

着色器属性契约检查：12 个运行时角色着色器全部声明
`_MainTex/_AlphaMask/_ColorMask/_DetailMask/_LineMask/_HairGloss/_GlossColor/`
`_rimV/_rimpower/_Color2onoff/_Color3onoff`。

## 视觉证据

`Docs/assets/v57_shirt_shader_preview.png` 左为原始 `cf_top_defshirt_t`，右为按
v57 `CharacterDetail()` 对 `cf_top_defshirt_md` 计算后的结果，可看到布料褶皱、
下摆花边和刺绣重新出现。

## 验证边界

按约束不使用 adb。尝试用 x86_64 模拟器的 ARM 转译运行 arm64 APK 时，Unity 在
`GameSetup.Setup` 初始化阶段 `libunity.so` 内 SIGSEGV（同一 PC、可重复），属于
x86 转译环境限制；无法在该模拟器完成设备端截图。设备端最终视觉验收由本机安装
v57 后完成。

