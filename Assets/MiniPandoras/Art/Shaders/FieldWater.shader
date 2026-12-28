// 입체 땅(Tools/PixelGen/highland.py)의 물: 강, 도랑, 폭포.
// 그림을 부드럽게 밀지 않고, 점(1/64칸) 하나하나가 초당 몇 번씩 제 빛깔 단계를 갈아 끼운다(팔레트 돌리기). 그래서 움직여도 도트로 보인다.
// - _MainTex: 이어 붙는 잡음 넷. R 넓은 물결, G 잔물결, B 거품 자리, A 아래로 길게 흐르는 물줄기(폭포)
// - _Ramp: 왼쪽(깊고 어두움)에서 오른쪽(반짝임)으로 가는 물빛 띠. 맨 오른쪽 칸이 거품이다.
// - 꼭짓점 색: R 물가에 가까운 정도, G 떨어지는 물인지, B·A 흐르는 쪽(0.5가 0). uv는 칸 단위이고, 떨어지는 물에서는 v가 아래로 잰 거리다.
// 빛은 땅과 같다: 둘레 빛 + 해(그림자, 구름 그늘).
Shader "MiniPandoras/Field Water"
{
    Properties
    {
        _MainTex ("Noise", 2D) = "gray" {}
        _Ramp ("Ramp", 2D) = "white" {}
        _StepsPerSecond ("Steps Per Second", Float) = 8
        _FlowTilesPerSecond ("Flow Tiles Per Second", Float) = 0.7
        _FallTilesPerSecond ("Fall Tiles Per Second", Float) = 4.5
    }

    HLSLINCLUDE
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

    TEXTURE2D(_MainTex);
    SAMPLER(sampler_MainTex);
    TEXTURE2D(_Ramp);
    SAMPLER(sampler_Ramp);

    CBUFFER_START(UnityPerMaterial)
        float4 _MainTex_ST;
        float4 _Ramp_TexelSize;
        float _StepsPerSecond;
        float _FlowTilesPerSecond;
        float _FallTilesPerSecond;
    CBUFFER_END

    TEXTURE2D(_SkyShadeMap);
    SAMPLER(sampler_SkyShadeMap);
    float4 _SkyShade;

    static const float DotsPerTile = 64;
    static const float NoiseTiles = 8;
    static const float3 GroundUp = float3(0, 0, -1);

    float2 ToDot(float2 tiles)
    {
        return (floor(tiles * DotsPerTile) + 0.5) / DotsPerTile;
    }

    float4 Noise(float2 tiles)
    {
        return SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, tiles / NoiseTiles, 0);
    }
    ENDHLSL

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+10" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile _ _SHADOWS_SOFT
            #pragma multi_compile _ _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float3 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                half4 color : COLOR;
                half fogFactor : TEXCOORD2;
            };

            Varyings Vertex(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.uv = input.uv;
                output.color = input.color;
                output.fogFactor = ComputeFogFactor(output.positionCS.z);
                return output;
            }

            // 잔잔한 물: 물결 두 겹이 엇갈려 흐르고, 가장 높은 데만 반짝인다. 물가에는 거품이 끊기며 핀다.
            float StillLevel(float2 at, float time, half4 surface, out float foam)
            {
                float2 flow = surface.ba * 2 - 1;
                float2 along = ToDot(flow * (time * _FlowTilesPerSecond));
                float2 across = ToDot(float2(-flow.y, flow.x) * (sin(time * 0.6) * 0.25) + flow * (time * _FlowTilesPerSecond * 0.45));
                float wide = Noise(at - along).r;
                float fine = Noise(at.yx + float2(3.3, 1.7) - across.yx).g;
                float shore = surface.r;
                float speckle = Noise(at - along * 0.6).b;
                // 물가의 흰 테 한 겹과, 그 바깥에서 숨 쉬듯 밀려났다 돌아오는 가는 테
                float reach = shore + (speckle - 0.5) * 0.5;
                float ring = 0.62 + 0.07 * sin(time * 1.3 + speckle * 5);
                foam = step(0.86, reach) + step(abs(reach - ring), 0.035);
                return 0.12 + wide * 0.34 + fine * 0.22 + shore * 0.2 + step(0.79, wide * 0.55 + fine * 0.45) * 0.3;
            }

            // 떨어지는 물: 물줄기가 점 단위로 내려온다. 위와 아래 끝은 하얗게 부서진다.
            float FallLevel(float2 at, float time, half4 surface, out float foam)
            {
                float2 down = float2(0, ToDot(float2(0, time * _FallTilesPerSecond)).y);
                float streak = Noise(at - down).a;
                float thin = Noise(at * float2(2, 1) + float2(1.9, 0) - down * 0.75).a;
                float torn = Noise(at - down).b;
                foam = step(0.66, streak * 0.6 + thin * 0.4) + step(1.05, surface.r + torn * 0.55);
                return 0.3 + streak * 0.5 + thin * 0.25;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                float time = floor(_Time.y * _StepsPerSecond) / _StepsPerSecond;
                float2 at = ToDot(input.uv);
                float foam;
                float level;
                if (input.color.g > 0.5)
                {
                    level = FallLevel(at, time, input.color, foam);
                }
                else
                {
                    level = StillLevel(at, time, input.color, foam);
                }

                // 띠의 맨 오른쪽 칸은 거품이다.
                float steps = _Ramp_TexelSize.z;
                float column = foam > 0 ? steps - 0.5 : clamp(floor(level * (steps - 1)), 0, steps - 2) + 0.5;
                half3 color = SAMPLE_TEXTURE2D_LOD(_Ramp, sampler_Ramp, float2(column / steps, 0.5), 0).rgb;

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.positionCS = input.positionCS;
                inputData.normalWS = GroundUp;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                Light sun = GetMainLight(TransformWorldToShadowCoord(input.positionWS), input.positionWS, half4(1, 1, 1, 1));
                float3 toSun = sun.direction;
                float2 shadeAt = input.positionWS.xy + toSun.xy * (input.positionWS.z / max(dot(toSun, GroundUp), 0.2));
                half shade = 1 - _SkyShade.w * SAMPLE_TEXTURE2D_LOD(_SkyShadeMap, sampler_SkyShadeMap, shadeAt * _SkyShade.z - _SkyShade.xy, 0).r;
                half3 light = SampleSH(GroundUp) + LightingLambert(sun.color * (sun.shadowAttenuation * shade), toSun, GroundUp);
                #if defined(_ADDITIONAL_LIGHTS)
                    uint count = GetAdditionalLightsCount();
                    LIGHT_LOOP_BEGIN(count)
                        Light lamp = GetAdditionalLight(lightIndex, input.positionWS);
                        light += LightingLambert(lamp.color * lamp.distanceAttenuation, lamp.direction, GroundUp);
                    LIGHT_LOOP_END
                #endif
                return half4(MixFog(color * light, input.fogFactor), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ColorMask R

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment

            float4 Vertex(float3 positionOS : POSITION) : SV_POSITION
            {
                return TransformWorldToHClip(TransformObjectToWorld(positionOS));
            }

            half Fragment(float4 positionCS : SV_POSITION) : SV_Target
            {
                return positionCS.z;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment

            float4 Vertex(float3 positionOS : POSITION) : SV_POSITION
            {
                return TransformWorldToHClip(TransformObjectToWorld(positionOS));
            }

            half4 Fragment() : SV_Target
            {
                return half4(GroundUp, 0);
            }
            ENDHLSL
        }
    }
}
