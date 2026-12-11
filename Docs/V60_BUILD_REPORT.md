# v60 皮肤 AlphaClip 修复报告

日期：2026-12-11

## 产物

```text
文件：KoikatsuSunshine_arm64_zh_static_v60.apk
大小：165248979 bytes
SHA256：9e4f77dfbf467d61ab9204576fb243a050f37c8f9496dde504324a8159e4a187
versionCode：63
```

下载：http://85.190.107.43:8000/KoikatsuSunshine_arm64_zh_static_v60.apk

## 根因

KKS 的皮肤（脸/身体）`AlphaClip` 只使用 `_AlphaMask` 与 `_alpha_a/_alpha_b`，
不使用 `_MainTex.a`。而 `create_skinface`/`create_skinbody` 生成的 RenderTexture
alpha 经常为 0；v57/v58 的 `main_skin` 用 `main.a` 参与 `clip`，会把整张脸、
整个身体裁掉，表现为脸异常、五官/身体部件缺失。

v60 正片改为：

```hlsl
fixed2 alphaMask = tex2D(_AlphaMask, TRANSFORM_TEX(uv, _AlphaMask)).xy;
fixed2 alphaVal = 1.0 - fixed2(_alpha_a, _alpha_b);
alphaVal = max(alphaVal, alphaMask);
clip(min(alphaVal.x, alphaVal.y) - 0.5);
```

皮肤描边 Pass 同样只按 `_AlphaMask` 裁切，避免 alpha=0 时连描边一起消失。

## 保留

- v58 的 `Cull Front` 描边 Pass、固定混合模式、顶点色唇/腮红 UV、
  `_nip/_nipsize` UV 缩放、缺失 `_DetailMask` 不压暗。
- v57 的 `create_topN` 颜色合成、`create_skinface` 唇线/腮红 UV、脸部件 alpha。

## 验证

```text
KKS ARM64 IL2CPP result: Succeeded size=832040668 errors=90
Shader error / error CS: 0
KKS_INPUT_LOCALIZATION_SELFTEST_OK
untranslated findings: 0
```

验证边界：不使用 adb；x86_64 模拟器 ARM 转译在 `GameSetup.Setup` 内
`libunity.so` SIGSEGV，真机 arm64 安装验收。

