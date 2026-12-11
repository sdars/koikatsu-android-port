#!/usr/bin/env python3
"""Generate the Android character shaders used by the Koikatsu port.

The generated shaders deliberately keep the complete Koikano property contract.
Unity drops a material value when a replacement shader does not declare the
property, so a small shader can silently erase hair gloss, clothing detail and
face overlay data during a platform swap.  Keep the contract broad here and
make the code consume the masks that the original character assets carry.
"""

from pathlib import Path
from string import Template


OUT = Path(__file__).resolve().parents[1] / "Assets" / "Resources" / "shaders" / "koikano"


PROPS = r'''
        _Color ("Color", Color) = (1,1,1,1)
        _Color2 ("Color2", Color) = (1,1,1,1)
        _Color3 ("Color3", Color) = (1,1,1,1)
        _ShadowColor ("Shadow Color", Color) = (0.628,0.628,0.628,1)
        _SpecularColor ("Specular Color", Color) = (1,1,1,0)
        _overcolor1 ("Over Color1", Color) = (1,1,1,1)
        _overcolor2 ("Over Color2", Color) = (1,1,1,1)
        _overcolor3 ("Over Color3", Color) = (1,1,1,1)
        _GlossColor ("Gloss Color", Color) = (0.849,0.849,0.849,1)
        _LineColor ("Line Color", Color) = (1,1,1,1)
        _EmissionColor ("Emission Color", Color) = (0,0,0,1)
        _Color1_2 ("Color1_2", Color) = (0.5,0.5,0.5,1)
        _Color2_2 ("Color2_2", Color) = (0.5,0.5,0.5,1)
        _Color3_2 ("Color3_2", Color) = (0.5,0.5,0.5,1)
        _ColorPattern1 ("Color Pattern 1", Color) = (1,1,1,1)
        _ColorPattern2 ("Color Pattern 2", Color) = (1,1,1,1)
        _ColorPattern3 ("Color Pattern 3", Color) = (1,1,1,1)
        _Color4 ("Color 4", Color) = (1,1,1,1)
        _Color5 ("Color 5", Color) = (1,1,1,1)
        _Color6 ("Color 6", Color) = (1,1,1,1)
        _Color7 ("Color 7", Color) = (1,1,1,1)
        _Cutoff ("Mask Clip Value", Range(0,1)) = 0.5
        _alpha ("Alpha", Range(0,1)) = 1
        _alpha_a ("alpha_a", Float) = 1
        _alpha_b ("alpha_b", Float) = 1
        _BumpScale ("Bump Scale", Float) = 1
        _rimpower ("Rim Width", Range(0,1)) = 0.5
        _rimV ("Rim Strength", Range(0,1)) = 0.5
        _SpeclarHeight ("Speclar Height", Range(0,1)) = 0.98
        _SpecularPower ("Specular Power", Range(0,1)) = 0
        _SpecularPowerNail ("Specular Power Nail", Range(0,1)) = 0
        _ShadowExtend ("Shadow Extend", Range(0,1)) = 1
        _ShadowExtendAnother ("Shadow Extend Another", Range(0,1)) = 0
        _DetailBLineG ("DetailB LineG", Float) = 0
        _DetailRLineR ("DetailR LineR", Float) = 0
        _notusetexspecular ("Not Use Tex Specular", Float) = 0
        _AnotherRampMatcap ("AnotherRamp Matcap", Float) = 0
        _AlphaMaskuv ("Alpha Mask UV", Float) = 0
        _ReferenceAlphaMaskuv ("Reference AlphaMask UV", Float) = 0
        _ColorMaskUse ("ColorMaskUse", Float) = 1
        _ColorMaskOn ("ColorMaskOn", Float) = 1
        _DetailMaskOn ("DetailMaskOn", Float) = 1
        _HairGlossOn ("HairGlossOn", Float) = 1
        _oldhair ("Old Hair", Float) = 0
        _GlossinShadowonoff ("Gloss in Shadow", Float) = 0
        _ReverseColor01 ("Reverse Color", Float) = 0
        _Color2onoff ("Color2 On", Float) = 1
        _Color3onoff ("Color3 On", Float) = 1
        _SrcBlend ("SrcBlend", Float) = 1
        _DstBlend ("DstBlend", Float) = 0
        _ZWrite ("ZWrite", Float) = 1
        _LineWidthS ("LineWidthS", Float) = 1
        _liquidftop ("liquidftop", Range(0,2)) = 0
        _liquidfbot ("liquidfbot", Range(0,2)) = 0
        _liquidbtop ("liquidbtop", Range(0,2)) = 0
        _liquidbbot ("liquidbbot", Range(0,2)) = 0
        _liquidface ("liquidface", Range(0,2)) = 0
        _DetailNormalMapScale ("Detail Normal Map Scale", Range(0,1)) = 0
        _nip_specular ("nip_specular", Range(0,1)) = 0.5
        _nipsize ("nipsize", Range(0,1)) = 0.5
        _nip ("nip", Float) = 0
        _tex1mask ("tex1 mask", Float) = 0
        _linetexon ("line tex on", Float) = 0
        _FaceNormalG ("Face Normal G", Range(0,1)) = 0
        _Mode ("Mode", Float) = 0
        _Metallic ("Metallic", Range(0,1)) = 0
        _Glossiness ("Smoothness", Range(0,1)) = 0.5
        _SpecularHighlights ("Specular Highlights", Float) = 1
        _GlossyReflections ("Glossy Reflections", Float) = 1
        _SmoothnessTextureChannel ("Smoothness Texture Channel", Float) = 0
        _OcclusionStrength ("Occlusion Strength", Range(0,1)) = 1
        _Parallax ("Parallax", Range(0,0.1)) = 0.02
        _EmissionBoost ("Emission Boost", Float) = 1
        _PatternScale1u ("Pattern Scale 1u", Float) = 1
        _PatternScale1v ("Pattern Scale 1v", Float) = 1
        _PatternScale2u ("Pattern Scale 2u", Float) = 0.5
        _PatternScale2v ("Pattern Scale 2v", Float) = 0.5
        _PatternScale3u ("Pattern Scale 3u", Float) = 0.5
        _PatternScale3v ("Pattern Scale 3v", Float) = 0.5
        _PatternOffset1u ("Pattern Offset 1u", Float) = 0.5
        _PatternOffset1v ("Pattern Offset 1v", Float) = 0.5
        _PatternOffset2u ("Pattern Offset 2u", Float) = 0.5
        _PatternOffset2v ("Pattern Offset 2v", Float) = 0.5
        _PatternOffset3u ("Pattern Offset 3u", Float) = 0.5
        _PatternOffset3v ("Pattern Offset 3v", Float) = 0.5
        _PatternRotator1 ("Pattern Rotator 1", Float) = 0.5
        _PatternRotator2 ("Pattern Rotator 2", Float) = 0.5
        _PatternRotator3 ("Pattern Rotator 3", Float) = 0.5
        _KanoVerShift ("Kano Version Shift", Float) = 0
        __dirty ("Dirty", Float) = 1
        _MainTex ("MainTex", 2D) = "white" {}
        _AlphaMask ("Alpha Mask", 2D) = "white" {}
        _NormalMap ("Normal Map", 2D) = "bump" {}
        _NormalMapDetail ("Normal Map Detail", 2D) = "bump" {}
        _ColorMask ("Color Mask", 2D) = "black" {}
        _DetailMask ("Detail Mask", 2D) = "black" {}
        _LineMask ("Line Mask", 2D) = "black" {}
        _HairGloss ("Gloss Mask", 2D) = "black" {}
        _AnotherRamp ("Another Ramp", 2D) = "white" {}
        _overtex1 ("Over Tex 1", 2D) = "black" {}
        _overtex2 ("Over Tex 2", 2D) = "black" {}
        _overtex3 ("Over Tex 3", 2D) = "black" {}
        _Texture2 ("Texture 2", 2D) = "black" {}
        _Texture3 ("Texture 3", 2D) = "black" {}
        _Texture4 ("Texture 4", 2D) = "black" {}
        _Texture5 ("Texture 5", 2D) = "black" {}
        _Texture6 ("Texture 6", 2D) = "black" {}
        _Texture7 ("Texture 7", 2D) = "black" {}
        _liquidmask ("Liquid Mask", 2D) = "black" {}
        _PatternMask1 ("Pattern Mask 1", 2D) = "black" {}
        _PatternMask2 ("Pattern Mask 2", 2D) = "black" {}
        _PatternMask3 ("Pattern Mask 3", 2D) = "black" {}
        _NormalMask ("Normal Mask", 2D) = "black" {}
        _paintmask ("Paint Mask", 2D) = "white" {}
        _texcoord ("Texcoord", 2D) = "white" {}
        _texcoord2 ("Texcoord2", 2D) = "white" {}
        _texcoord3 ("Texcoord3", 2D) = "white" {}
        _texcoord4 ("Texcoord4", 2D) = "white" {}
        _LiquidTiling ("Liquid Tiling", Vector) = (1,1,2,2)
        _paint1 ("paint1", Vector) = (0,0,0,0.5)
        _paint2 ("paint2", Vector) = (0,0,0,0.5)
        _hokuro ("hokuro", Vector) = (0,0,0,0.5)
        _tex4uv ("tex4uv", Vector) = (0,0,1,1)
        _tex5uv ("tex5uv", Vector) = (0,0,1,1)
        _grad ("Grad", Vector) = (0,0,0,1)
        _uv2 ("UV2", Vector) = (1,1,0,0)
        _rotation2 ("Rotation2", Float) = 0
        _Blend ("Blend", Float) = 0.5
'''


TEMPLATE = Template(r'''Shader "$name"
{
    Properties
    {
$props
    }
    SubShader
    {
        Tags { "Queue"="$queue" "RenderType"="$rendertype" "IgnoreProjector"="True" }
        $blend
        $zwrite
        Cull Off
$outline
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "KoikanoCharacter.cginc"

            v2f_char vert(appdata_char v) { return CharVert(v); }

            fixed4 frag(v2f_char i) : SV_Target
            {
$body
            }
            ENDCG
        }
    }
    Fallback Off
}
''')


OUTLINE_PASS = r'''        Pass
        {
            Name "OUTLINE"
            Cull Front
            Blend Off
            ZWrite On
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST;
            sampler2D _AlphaMask;
            float4 _AlphaMask_ST;
            float _Cutoff;
            float _alpha;
            float _linewidthG;
            float4 _LineColorG;

            struct appdata_outline
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float2 uv : TEXCOORD0;
            };

            struct v2f_outline
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            v2f_outline vert(appdata_outline v)
            {
                v.vertex.xyz += normalize(v.normal) * (_linewidthG * 0.0026);
                v2f_outline o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                return o;
            }

            fixed4 frag(v2f_outline i) : SV_Target
            {
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(i.uv, _MainTex));
                fixed mask = tex2D(_AlphaMask, TRANSFORM_TEX(i.uv, _AlphaMask)).r;
                clip(main.a * mask * _alpha - _Cutoff);
                return fixed4(_LineColorG.rgb, 1.0);
            }
            ENDCG
        }
'''


OUTLINE_PASS_SKIN = OUTLINE_PASS.replace(
    "clip(main.a * mask * _alpha - _Cutoff);",
    "clip(mask * _alpha - _Cutoff);")


CLOTHES_BODY = r'''
                float2 uv = i.uv;
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                fixed3 col = main.rgb;
                if (_ColorMaskOn > 0.5 && _ColorMaskUse > 0.5)
                    col *= CharacterColorMask(uv, fixed3(1,1,1));
                col = CharacterDetail(col, uv, 1.0);
                fixed alpha = CharacterAlpha(uv, main.a);
                clip(alpha - _Cutoff);
                float light = CharacterLight(i.normalWS);
                col *= lerp(_ShadowColor.rgb, fixed3(1,1,1), saturate(light));
                return fixed4(saturate(col), 1.0);
'''

CLOTHES_ALPHA_BODY = r'''
                float2 uv = i.uv;
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                fixed3 col = main.rgb;
                if (_ColorMaskOn > 0.5 && _ColorMaskUse > 0.5)
                    col *= CharacterColorMask(uv, fixed3(1,1,1));
                col = CharacterDetail(col, uv, 0.75);
                fixed alpha = CharacterAlpha(uv, main.a);
                clip(alpha - 0.001);
                float light = CharacterLight(i.normalWS);
                col *= lerp(_ShadowColor.rgb, fixed3(1,1,1), saturate(light));
                return fixed4(saturate(col), alpha);
'''

HAIR_BODY = r'''
                float2 uv = i.uv;
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                fixed3 col = main.rgb;
                if (_ColorMaskOn > 0.5)
                    col *= CharacterColorMask(uv, fixed3(1,1,1));
                else
                    col *= _Color.rgb;
                fixed4 d = tex2D(_DetailMask, TRANSFORM_TEX(uv, _DetailMask));
                if (_DetailMaskOn > 0.5)
                    col *= lerp(0.80, 1.0, saturate(d.g));
                float gloss = 0.0;
                if (_HairGlossOn > 0.5)
                    gloss = tex2D(_HairGloss, TRANSFORM_TEX(uv, _HairGloss)).r;
                float3 n = normalize(i.normalWS);
                float3 v = normalize(_WorldSpaceCameraPos.xyz - i.posWS);
                float3 h = normalize(v + normalize(_WorldSpaceLightPos0.xyz));
                float spec = pow(saturate(dot(n, h)), 24.0) * gloss;
                col += spec * _GlossColor.rgb;
                col = CharacterRim(i.normalWS, i.posWS, col);
                fixed alpha = CharacterAlpha(uv, main.a);
                clip(alpha - _Cutoff);
                col *= lerp(_ShadowColor.rgb, fixed3(1,1,1), 0.55 + 0.45 * CharacterLight(i.normalWS));
                return fixed4(saturate(col), alpha);
'''

SKIN_BODY = r'''
                float2 uv = i.uv;
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                // Face and body _MainTex are the baked create_* render textures.
                // Skin colour is already in the bake; multiplying _Color again
                // double-tints the whole face.
                fixed3 col = main.rgb;
                float2 boobUV = i.uv1 - 0.5;
                float uvLength = saturate(length(boobUV) * 16.6667 - 1.0);
                float2 nippleScale = _nipsize * float2(-1.4, 0.7) + float2(2.0, -0.5);
                float2 nippleUV = i.uv1 * nippleScale.x + nippleScale.y - i.uv1;
                float2 nippleUV2 = uvLength * nippleUV + i.uv1;
                float2 nippleMaskUV = i.uv1 * i.color.x;
                nippleUV2 = nippleUV2 * i.color.x - nippleMaskUV;
                float2 overtex1UV = _nip * nippleUV2 + nippleMaskUV;
                fixed4 over1 = tex2D(_overtex1, TRANSFORM_TEX(overtex1UV, _overtex1)) * _overcolor1;
                col = lerp(col, over1.rgb, saturate(over1.a));
                float2 overtex2UV = i.uv2 * i.color.b;
                fixed4 over2 = tex2D(_overtex2, TRANSFORM_TEX(overtex2UV, _overtex2)) * _overcolor2;
                col = lerp(col, over2.rgb, saturate(over2.a));
                fixed4 over3 = tex2D(_overtex3, TRANSFORM_TEX(i.uv3, _overtex3)) * _overcolor3;
                col = lerp(col, over3.rgb, saturate(over3.a));
                fixed4 d = tex2D(_DetailMask, TRANSFORM_TEX(uv, _DetailMask));
                if (_DetailMaskOn > 0.5)
                    col *= lerp(0.90, 1.0, saturate(d.g));
                // KKS skin AlphaClip uses _AlphaMask + _alpha_a/_alpha_b only;
                // the baked face/body texture alpha is often zero and must not
                // clip the whole head or body away.
                fixed2 alphaMask = tex2D(_AlphaMask, TRANSFORM_TEX(uv, _AlphaMask)).xy;
                fixed2 alphaVal = 1.0 - fixed2(_alpha_a, _alpha_b);
                alphaVal = max(alphaVal, alphaMask);
                fixed alpha = min(alphaVal.x, alphaVal.y);
                clip(alpha - 0.5);
                col *= lerp(_ShadowColor.rgb, fixed3(1,1,1), 0.88 + 0.12 * CharacterLight(i.normalWS));
                return fixed4(saturate(col), 1.0);
'''

FACE_BODY = r'''
                float2 uv = i.uv;
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                fixed3 col = main.rgb * _Color.rgb;
                // Face overlays (brow, lash line, nose shadow) carry their own
                // alpha; the outfit-style _AlphaMask is black on these
                // materials and would clip the whole overlay away.
                fixed alpha = saturate(main.a * _alpha * _Color.a);
                clip(alpha - 0.001);
                return fixed4(saturate(col), alpha);
'''

EYE_BODY = r'''
                float2 uv = i.uv;
                fixed4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                fixed3 col = main.rgb * _Color.rgb;
                fixed4 over1 = tex2D(_overtex1, TRANSFORM_TEX(uv, _overtex1)) * _overcolor1;
                col += over1.rgb * over1.a;
                fixed alpha = saturate(main.a * _alpha * _Color.a);
                clip(alpha - 0.001);
                return fixed4(saturate(col), alpha);
'''


SHADERS = [
    ("Koikano/main_clothes_opaque", "Koikano_main_clothes_opaque", "AlphaTest", "TransparentCutout", "Blend Off", "ZWrite On", CLOTHES_BODY, True),
    ("Koikano/main_clothes_alpha", "Koikano_main_clothes_alpha", "Transparent", "TransparentCutout", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", CLOTHES_ALPHA_BODY, True),
    ("Koikano/main_clothes_item", "Koikano_main_clothes_item", "AlphaTest", "TransparentCutout", "Blend Off", "ZWrite On", CLOTHES_BODY, True),
    ("Koikano/main_clothes_item_glasses", "Koikano_main_clothes_item_glasses", "Transparent", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", CLOTHES_ALPHA_BODY, True),
    ("Koikano/main_clothes_emblem", "Koikano_main_clothes_emblem", "Transparent", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", CLOTHES_ALPHA_BODY, True),
    ("Koikano/hair_main_sun_front", "Koikano_hair_main_sun_front", "Transparent+40", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", HAIR_BODY, True),
    ("Koikano/hair_main_sun", "Koikano_hair_main_sun", "Transparent+39", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", HAIR_BODY, True),
    ("Koikano/main_skin", "Koikano_main_skin", "AlphaTest", "TransparentCutout", "Blend Off", "ZWrite On", SKIN_BODY, True),
    ("Koikano/main_eyeb", "Koikano_main_eyeb", "Transparent", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", FACE_BODY, False),
    ("Koikano/main_nose", "Koikano_main_nose", "Transparent", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", FACE_BODY, False),
    ("Koikano/main_eyew", "Koikano_main_eyew", "Transparent", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", FACE_BODY, False),
    ("Koikano/main_eye", "Koikano_main_eye", "Transparent-98", "Transparent", "Blend SrcAlpha OneMinusSrcAlpha", "ZWrite Off", EYE_BODY, False),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, filename, queue, rendertype, blend, zwrite, body, outline in SHADERS:
        path = OUT / (filename + ".shader")
        outline_source = OUTLINE_PASS_SKIN if name == "Koikano/main_skin" else OUTLINE_PASS
        path.write_text(TEMPLATE.substitute(
            name=name, props=PROPS, queue=queue, rendertype=rendertype,
            blend=blend, zwrite=zwrite, body=body,
            outline=outline_source if outline else ""), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
