#ifndef KOIKANO_CHARACTER_INCLUDED
#define KOIKANO_CHARACTER_INCLUDED

#include "UnityCG.cginc"
#include "Lighting.cginc"

sampler2D _MainTex;
float4 _MainTex_ST;
sampler2D _AlphaMask;
float4 _AlphaMask_ST;
sampler2D _ColorMask;
float4 _ColorMask_ST;
sampler2D _DetailMask;
float4 _DetailMask_ST;
sampler2D _LineMask;
float4 _LineMask_ST;
sampler2D _HairGloss;
float4 _HairGloss_ST;
sampler2D _overtex1;
float4 _overtex1_ST;
sampler2D _overtex2;
float4 _overtex2_ST;
sampler2D _overtex3;
float4 _overtex3_ST;

fixed4 _Color;
fixed4 _Color2;
fixed4 _Color3;
fixed4 _ShadowColor;
fixed4 _SpecularColor;
fixed4 _overcolor1;
fixed4 _overcolor2;
fixed4 _overcolor3;
fixed4 _GlossColor;
fixed4 _LineColor;
float _Cutoff;
float _alpha;
float _alpha_a;
float _alpha_b;
float _rimpower;
float _rimV;
float _Color2onoff;
float _Color3onoff;
float _SpeclarHeight;
float _SpecularPower;
float _SpecularPowerNail;
float _ShadowExtend;
float _ShadowExtendAnother;
float _DetailBLineG;
float _DetailRLineR;
float _notusetexspecular;
float _nip;
float _nipsize;
float _tex1mask;
float _ColorMaskUse;
float _ColorMaskOn;
float _DetailMaskOn;
float _HairGlossOn;
float _oldhair;
float _BumpScale;

struct appdata_char
{
    float4 vertex : POSITION;
    float3 normal : NORMAL;
    float4 tangent : TANGENT;
    float4 color : COLOR;
    float2 uv : TEXCOORD0;
    float2 uv1 : TEXCOORD1;
    float2 uv2 : TEXCOORD2;
    float2 uv3 : TEXCOORD3;
};

struct v2f_char
{
    float4 pos : SV_POSITION;
    float2 uv : TEXCOORD0;
    float2 uv1 : TEXCOORD1;
    float2 uv2 : TEXCOORD2;
    float2 uv3 : TEXCOORD3;
    float3 normalWS : TEXCOORD4;
    float3 posWS : TEXCOORD5;
    float4 color : COLOR;
};

v2f_char CharVert(appdata_char v)
{
    v2f_char o;
    o.pos = UnityObjectToClipPos(v.vertex);
    o.uv = v.uv;
    o.uv1 = v.uv1;
    o.uv2 = v.uv2;
    o.uv3 = v.uv3;
    o.normalWS = UnityObjectToWorldNormal(v.normal);
    o.posWS = mul(unity_ObjectToWorld, v.vertex).xyz;
    o.color = v.color;
    return o;
}

float CharacterLight(float3 normalWS)
{
    float3 l = normalize(_WorldSpaceLightPos0.xyz);
    float ndl = saturate(dot(normalize(normalWS), l) * 0.5 + 0.5);
    float ambient = saturate(UNITY_LIGHTMODEL_AMBIENT.rgb + 0.35);
    return saturate(0.45 + 0.55 * ndl) * (0.85 + 0.15 * ambient);
}

fixed3 CharacterColorMask(float2 uv, fixed3 baseColor)
{
    fixed4 m = tex2D(_ColorMask, TRANSFORM_TEX(uv, _ColorMask));
    fixed3 c = baseColor;
    c = lerp(c, _Color.rgb, saturate(m.r));
    c = lerp(c, _Color2.rgb, saturate(m.g * _Color2onoff));
    c = lerp(c, _Color3.rgb, saturate(m.b * _Color3onoff));
    return c;
}

fixed CharacterAlpha(float2 uv, fixed mainAlpha)
{
    fixed mask = tex2D(_AlphaMask, TRANSFORM_TEX(uv, _AlphaMask)).r;
    return saturate(mainAlpha * mask * _alpha);
}

fixed3 CharacterDetail(fixed3 color, float2 uv, fixed amount)
{
    fixed4 d = tex2D(_DetailMask, TRANSFORM_TEX(uv, _DetailMask));
    fixed4 l = tex2D(_LineMask, TRANSFORM_TEX(uv, _LineMask));
    float fold = saturate(d.g * amount);
    float edge = saturate((d.b * 0.70 + d.r * 0.30 + l.r * 0.30) * amount);
    color *= lerp(1.0, 0.74, fold);
    color = lerp(color, color * 0.62, edge);
    return color;
}

fixed3 CharacterRim(float3 normalWS, float3 posWS, fixed3 color)
{
    float3 viewDir = normalize(_WorldSpaceCameraPos.xyz - posWS);
    float fresnel = 1.0 - saturate(dot(normalize(normalWS), viewDir));
    float rim = pow(fresnel, _rimpower * 8.0 + 1.0) * _rimV;
    return color + rim * _SpecularColor.rgb;
}

#endif
