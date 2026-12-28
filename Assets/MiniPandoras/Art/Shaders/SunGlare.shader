// HD-2D 필드에 걸린 해의 눈부심(World.SunGlare). 화면에 붙여 빛처럼 더해 그린다.
// 조각(빛살·고리·무지갯빛 점)은 해에서 화면 가운데를 지나는 줄 위에 놓이고, 그 줄을 따라 기운다.
Shader "MiniPandoras/Sun Glare"
{
    Properties
    {
        [NoScaleOffset] _MainTex ("Glare Pieces", 2D) = "black" {}
        [HideInInspector] _Sun ("Sun On Screen", Vector) = (0.4, 0.86, 0, 0)
        [HideInInspector] _Tint ("Tint", Color) = (1, 1, 1, 1)
    }

    SubShader
    {
        Tags { "Queue" = "Transparent+50" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }
        Blend One One
        ZWrite Off
        ZTest Always
        Cull Off
        // 인물이 그려진 자리(Sprite Lit 3D의 _FigureStencil)는 덮지 않는다. 더해 그리는 빛이 검은 옷과 머리를 뿌옇게 만든다.
        Stencil
        {
            Ref 1
            ReadMask 1
            Comp NotEqual
        }

        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _Sun;
                half4 _Tint;
            CBUFFER_END

            struct Attributes
            {
                float3 corner : POSITION;
                float2 uv : TEXCOORD0;
                // x: 줄 위의 자리(해 0, 화면 가운데 0.5), y: 반지름(화면 세로의 절반이 1), z: 세기, w: 좌우로 도는 폭
                float4 placing : TEXCOORD1;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half strength : TEXCOORD1;
            };

            Varyings Vertex(Attributes input)
            {
                float aspect = _ScreenParams.x / _ScreenParams.y;
                float2 sun = _Sun.xy * float2(aspect, 1);
                float2 up = normalize(sun);
                float turn = input.placing.w * sin(_Time.y * 0.35 + input.placing.y * 9);
                up = float2(up.x * cos(turn) - up.y * sin(turn), up.x * sin(turn) + up.y * cos(turn));
                float2 at = sun * (1 - 2 * input.placing.x) + (up * input.corner.y + float2(up.y, -up.x) * input.corner.x) * input.placing.y;

                Varyings output;
                output.positionCS = float4(at.x / aspect, at.y * _ProjectionParams.x, UNITY_NEAR_CLIP_VALUE, 1);
                output.uv = input.uv;
                output.strength = input.placing.z;
                return output;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                return half4(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv).rgb * _Tint.rgb * input.strength, 0);
            }
            ENDHLSL
        }
    }
}
