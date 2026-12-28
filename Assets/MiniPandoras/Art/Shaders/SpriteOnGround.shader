// 땅에 눕혀 풀잎 위로 띄운 효과(해 문양, 유사지옥, 그림자 웅덩이 …). 띄운 만큼 그 위에 선 인물보다 앞에 와서 발목 아래가 잘리므로,
// 인물이 그려진 자리(Sprite Lit 3D의 _FigureStencil)는 덮지 않는다. 색 층은 보통으로, 빛 층은 더해 그린다(_DstBlend).
// 나머지는 URP의 Sprite-Unlit-Default를 그대로 따른다(뒤집기·인스턴싱이 같게 동작하도록).
Shader "MiniPandoras/Sprite On Ground"
{
    Properties
    {
        _MainTex ("Sprite Texture", 2D) = "white" {}
        [Enum(Normal, 10, Add, 1)] _DstBlend ("Blend", Float) = 10
        [HideInInspector] _Color ("Tint", Color) = (1,1,1,1)
        [HideInInspector] _RendererColor ("RendererColor", Color) = (1,1,1,1)
        [HideInInspector] _AlphaTex ("External Alpha", 2D) = "white" {}
        [HideInInspector] _EnableExternalAlpha ("Enable External Alpha", Float) = 0
    }

    SubShader
    {
        Tags {"Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }

        Blend SrcAlpha [_DstBlend], Zero One
        Cull Off
        ZWrite Off
        Stencil
        {
            Ref 1
            ReadMask 1
            Comp NotEqual
        }

        Pass
        {
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"

            #pragma vertex UnlitVertex
            #pragma fragment GroundFragment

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
                float _DstBlend;
            CBUFFER_END

            Varyings UnlitVertex(Attributes input)
            {
                UNITY_SKINNED_VERTEX_COMPUTE(input);
                input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);

                Varyings o = CommonUnlitVertex(input);
                o.color = input.color * _Color * unity_SpriteColor;
                return o;
            }

            half4 GroundFragment(Varyings input) : SV_Target
            {
                return SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv) * input.color;
            }
            ENDHLSL
        }
    }
}
