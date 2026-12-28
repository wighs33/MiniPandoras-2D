// 무엇에도 가리지 않고 늘 제 색으로 보이는 표시(조종하는 인물의 머리 위 역삼각형). 나무나 집 앞을 지나도, 밤이나 그늘에서도 똑같이 보인다.
// 뒤집기·인스턴싱은 SpriteAdditive처럼 URP의 Sprite-Unlit-Default를 따른다.
// 반투명이 아니라 알파를 자르고 깊이를 쓴다. 깊이를 남기지 않으면 거리 흐림이 뒤에 있는 먼 땅을 보고 표시까지 뿌옇게 만든다. 스텐실은 인물처럼 햇살이 덮지 않게 한다.
Shader "MiniPandoras/Sprite Marker"
{
    Properties
    {
        _MainTex ("Sprite Texture", 2D) = "white" {}
        [HideInInspector] _Color ("Tint", Color) = (1,1,1,1)
        [HideInInspector] _RendererColor ("RendererColor", Color) = (1,1,1,1)
        [HideInInspector] _AlphaTex ("External Alpha", 2D) = "white" {}
        [HideInInspector] _EnableExternalAlpha ("Enable External Alpha", Float) = 0
    }

    SubShader
    {
        Tags {"Queue" = "AlphaTest+49" "RenderType" = "TransparentCutout" "RenderPipeline" = "UniversalPipeline" }

        Cull Off
        ZTest Always
        Stencil
        {
            Ref 1
            WriteMask 1
            Pass Replace
        }

        Pass
        {
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex UnlitVertex
            #pragma fragment MarkerFragment

            struct Attributes
            {
                COMMON_2D_INPUTS
                half4 color : COLOR;
                UNITY_SKINNED_VERTEX_INPUTS
            };

            struct Varyings
            {
                COMMON_2D_OUTPUTS
                half4 color : COLOR;
            };

            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/2DCommon.hlsl"

            #pragma multi_compile_instancing
            #pragma multi_compile _ SKINNED_SPRITE

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
            CBUFFER_END

            Varyings UnlitVertex(Attributes input)
            {
                UNITY_SKINNED_VERTEX_COMPUTE(input);
                input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);

                Varyings o = CommonUnlitVertex(input);
                o.color = input.color * _Color * unity_SpriteColor;
                return o;
            }

            half4 MarkerFragment(Varyings input) : SV_Target
            {
                // 인물과 같은 거름(SpriteLit3D의 CrispDot): 점의 경계만 화면 화소 하나 폭으로 섞는다.
                uint width, height;
                _MainTex.GetDimensions(width, height);
                float2 at = input.uv * float2(width, height);
                float2 edge = floor(at + 0.5);
                at = edge + clamp((at - edge) / clamp(fwidth(at), 1e-4, 1), -0.5, 0.5);
                half4 color = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, at / float2(width, height)) * input.color;
                clip(color.a - 0.5);
                return half4(color.rgb, 1);
            }
            ENDHLSL
        }
    }
}
