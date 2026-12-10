Shader "Koikano/create_skinface"
{
    Properties
    {
        _MainTex ("Main Tex", 2D) = "white" {}
        _ColorMask ("Color Mask", 2D) = "white" {}
        _Texture5 ("Lip Line Tex", 2D) = "black" {}
        _Texture4 ("Cheek Tex", 2D) = "black" {}
        _Texture6 ("Mole Tex", 2D) = "black" {}
        _Texture3 ("Paint 1", 2D) = "black" {}
        _Texture7 ("Paint 2", 2D) = "black" {}
        _paintmask ("Paint Mask", 2D) = "white" {}
        _Color ("Color", Color) = (1,1,1,1)
        _Color2 ("Color 2", Color) = (1,1,1,1)
        _Color6 ("Color 6 Mole", Color) = (1,1,1,1)
        _Color5 ("Color 5 Lip Line", Color) = (1,1,1,1)
        _Color4 ("Color 4 Cheek", Color) = (1,1,1,1)
        _Color3 ("Color 3 Paint 1", Color) = (1,1,1,1)
        _Color7 ("Color 7 Paint 2", Color) = (1,1,1,1)
        _tex4uv ("Cheek Layout", Vector) = (0,0,0,0.5)
        _tex5uv ("Lip Layout", Vector) = (0,0,0,0.5)
        _paint1 ("Paint 1 Layout", Vector) = (0,0,0,0.5)
        _paint2 ("Paint 2 Layout", Vector) = (0,0,0,0.5)
        _hokuro ("Mole Layout", Vector) = (0,0,0,0.5)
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
            sampler2D _Texture5;
            sampler2D _Texture4;
            sampler2D _Texture6;
            sampler2D _Texture3;
            sampler2D _Texture7;
            sampler2D _paintmask;
            float4 _paintmask_ST;
            float4 _Color;
            float4 _Color2;
            float4 _Color6;
            float4 _Color5;
            float4 _Color4;
            float4 _Color3;
            float4 _Color7;
            float4 _tex4uv;
            float4 _tex5uv;
            float4 _paint1;
            float4 _paint2;
            float4 _hokuro;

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

            float2 LipUv(float2 uv, float4 layout)
            {
                float2 scale = 1.0 - layout.zw;
                return scale * (uv + layout.xy) + (0.5 - scale);
            }

            float2 LayoutUv(float2 uv, float4 layout)
            {
                float scale = 2.0 - layout.w * 2.0;
                float2 centered = scale * (2.0 * (uv + layout.xy) - 1.0);
                float angle = layout.z * 6.28318530718;
                float s = sin(angle);
                float c = cos(angle);
                return float2(c * centered.x + s * centered.y,
                              -s * centered.x + c * centered.y) + 0.5;
            }

            fixed4 BlendLayer(fixed4 baseColor, sampler2D tex, float2 uv, fixed4 color)
            {
                fixed4 sampleColor = tex2D(tex, uv);
                return lerp(baseColor, sampleColor * color, saturate(sampleColor.a * color.a));
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 uv = i.uv;
                fixed4 mainTex = tex2D(_MainTex, TRANSFORM_TEX(uv, _MainTex));
                fixed3 baseColor = (1.0 + mainTex.r * (_Color.rgb - 1.0))
                    * (1.0 + mainTex.g * (_Color2.rgb - 1.0));
                baseColor = max(baseColor, mainTex.b);
                baseColor *= tex2D(_ColorMask, TRANSFORM_TEX(uv, _ColorMask)).rgb;
                fixed4 result = fixed4(saturate(baseColor), 1.0);

                result = BlendLayer(result, _Texture5, LipUv(uv, _tex5uv), _Color5);
                result = BlendLayer(result, _Texture4, LayoutUv(uv, _tex4uv), _Color4);
                result = BlendLayer(result, _Texture6, LayoutUv(uv, _hokuro), _Color6);

                fixed4 paintMask = tex2D(_paintmask, TRANSFORM_TEX(uv, _paintmask));
                fixed4 paint1 = tex2D(_Texture3, LayoutUv(uv, _paint1));
                result = lerp(result, paint1 * _Color3, saturate(paint1.a * _Color3.a * paintMask.r));
                fixed4 paint2 = tex2D(_Texture7, LayoutUv(uv, _paint2));
                result = lerp(result, paint2 * _Color7, saturate(paint2.a * _Color7.a * paintMask.r));
                return result;
            }
            ENDCG
        }
    }
    Fallback Off
}
