Shader "Koikano/create_topN"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _Color2 ("Color2", Color) = (1,1,1,1)
        _Color3 ("Color3", Color) = (1,1,1,1)
        _Color1_2 ("Color1_2", Color) = (0.5,0.5,0.5,1)
        _Color2_2 ("Color2_2", Color) = (0.5,0.5,0.5,1)
        _Color3_2 ("Color3_2", Color) = (0.5,0.5,0.5,1)
        _MainTex ("MainTex", 2D) = "white" {}
        _ColorMask ("ColorMask", 2D) = "black" {}
        _PatternMask1 ("PatternMask1", 2D) = "white" {}
        _PatternMask2 ("PatternMask2", 2D) = "white" {}
        _PatternMask3 ("PatternMask3", 2D) = "white" {}
        _PatternScale1u ("PatternScale1u", Range(0,1)) = 0.5
        _PatternScale1v ("PatternScale1v", Range(0,1)) = 0.5
        _PatternScale2u ("PatternScale2u", Range(0,1)) = 0.5
        _PatternScale2v ("PatternScale2v", Range(0,1)) = 0.5
        _PatternScale3u ("PatternScale3u", Range(0,1)) = 0.5
        _PatternScale3v ("PatternScale3v", Range(0,1)) = 0.5
        _PatternOffset1u ("PatternOffset1u", Float) = 0.5
        _PatternOffset1v ("PatternOffset1v", Float) = 0.5
        _PatternOffset2u ("PatternOffset2u", Float) = 0.5
        _PatternOffset2v ("PatternOffset2v", Float) = 0.5
        _PatternOffset3u ("PatternOffset3u", Float) = 0.5
        _PatternOffset3v ("PatternOffset3v", Float) = 0.5
        _PatternRotator1 ("PatternRotator1", Float) = 0.5
        _PatternRotator2 ("PatternRotator2", Float) = 0.5
        _PatternRotator3 ("PatternRotator3", Float) = 0.5
        _Cutoff ("Cutoff", Float) = 0.5
        _SrcBlend ("SrcBlend", Float) = 1
        _DstBlend ("DstBlend", Float) = 0
        _ZWrite ("ZWrite", Float) = 1
        _alpha ("Alpha", Range(0,1)) = 1
        _alpha_a ("alpha_a", Float) = 1
        _alpha_b ("alpha_b", Float) = 1
        _BumpScale ("Bump Scale", Float) = 1
        _overcolor1 ("overcolor1", Color) = (1,1,1,1)
        _overcolor2 ("overcolor2", Color) = (1,1,1,1)
        _overcolor3 ("overcolor3", Color) = (1,1,1,1)
        _overtex1 ("overtex1", 2D) = "black" {}
        _overtex2 ("overtex2", 2D) = "black" {}
        _overtex3 ("overtex3", 2D) = "black" {}
        _ColorPattern1 ("Color Pattern 1", Color) = (1,1,1,1)
        _ColorPattern2 ("Color Pattern 2", Color) = (1,1,1,1)
        _ColorPattern3 ("Color Pattern 3", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "Queue"="Geometry" "RenderType"="Opaque" "IgnoreProjector"="True" }
        Blend Off
        ZWrite On
        Cull Back
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0

            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST;
            sampler2D _ColorMask;
            float4 _ColorMask_ST;
            sampler2D _PatternMask1;
            float4 _PatternMask1_ST;
            sampler2D _PatternMask2;
            float4 _PatternMask2_ST;
            sampler2D _PatternMask3;
            float4 _PatternMask3_ST;
            float4 _Color;
            float4 _Color2;
            float4 _Color3;
            float4 _Color1_2;
            float4 _Color2_2;
            float4 _Color3_2;
            float _PatternScale1u;
            float _PatternScale1v;
            float _PatternScale2u;
            float _PatternScale2v;
            float _PatternScale3u;
            float _PatternScale3v;
            float _PatternOffset1u;
            float _PatternOffset1v;
            float _PatternOffset2u;
            float _PatternOffset2v;
            float _PatternOffset3u;
            float _PatternOffset3v;
            float _PatternRotator1;
            float _PatternRotator2;
            float _PatternRotator3;

            struct appdata
            {
                float4 vertex : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                return o;
            }

            float2 PatternUV(float2 uv, float2 tiling, float2 offs, float rotator)
            {
                float2 scale = 20.0 - 19.0 * tiling;
                float2 q = (uv + 2.0 * offs - 1.0) * scale;
                float angle = (rotator - 0.5) * 6.28318530718;
                float s = sin(angle);
                float c = cos(angle);
                return float2(c * q.x + s * q.y, -s * q.x + c * q.y) + 0.5;
            }

            float3 PatternTint(sampler2D pattern, float2 uv, float4 patternColor, float4 baseColor)
            {
                float patternMask = tex2D(pattern, uv).r;
                float t = max(patternMask, 1.0 - patternColor.a);
                return lerp(patternColor.rgb, baseColor.rgb, saturate(t));
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 uv = i.uv;
                float4 main = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                float4 mask = tex2D(_ColorMask, TRANSFORM_TEX(uv, _ColorMask));

                float2 uv1 = PatternUV(uv, float2(_PatternScale1u, _PatternScale1v),
                    float2(_PatternOffset1u, _PatternOffset1v), _PatternRotator1);
                float2 uv2 = PatternUV(uv, float2(_PatternScale2u, _PatternScale2v),
                    float2(_PatternOffset2u, _PatternOffset2v), _PatternRotator2);
                float2 uv3 = PatternUV(uv, float2(_PatternScale3u, _PatternScale3v),
                    float2(_PatternOffset3u, _PatternOffset3v), _PatternRotator3);

                float3 c1 = PatternTint(_PatternMask1, TRANSFORM_TEX(uv1, _PatternMask1), _Color1_2, _Color);
                float3 c2 = PatternTint(_PatternMask2, TRANSFORM_TEX(uv2, _PatternMask2), _Color2_2, _Color2);
                float3 c3 = PatternTint(_PatternMask3, TRANSFORM_TEX(uv3, _PatternMask3), _Color3_2, _Color3);

                float3 col = float3(1.0, 1.0, 1.0);
                col = lerp(col, c1, saturate(mask.r));
                col = lerp(col, c2, saturate(mask.g));
                col = lerp(col, c3, saturate(mask.b));

                return fixed4(saturate(col * min(main.rgb, 1.0)), main.a);
            }
            ENDCG
        }
    }
    Fallback Off
}
