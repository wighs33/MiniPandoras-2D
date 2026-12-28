// HD-2D 필드의 도트 그림(바닥 그림, 세운 인물·소품·집)을 해와 빛으로 비추는 재질.
// - 알파를 잘라(cutout) 깊이를 쓰므로 앞뒤가 정렬 순서가 아니라 실제 자리로 정해지고, 해 그림자를 드리우고 받는다.
// - 법선은 늘 땅의 위쪽(-Z)이다. 세운 그림도 땅과 똑같이 밝아서, 밝기 차이는 그림자에서만 난다(같은 자리의 땅과 인물이 어긋나 보이지 않는다).
// - SpriteRenderer.color나 재질 _Color의 알파가 1보다 작으면 그만큼 화면 격자로 듬성듬성 지운다(나무·집 뒤의 인물이 비쳐 보이게, 깊이를 그대로 쓰면서. World.Occluder).
// 좌우 뒤집기는 URP의 스프라이트 셰이더처럼 unity_SpriteProps로 한다.
// 잔디·잎 덩어리처럼 카드 여러 장을 묶은 메시(_CARD_MESH)는 메시의 꼭짓점 색과 법선을 쓴다(잎 덩어리는 수관 바깥을 향해 해 쪽이 밝다).
// 부피가 있는 모형(_FACE_LIT: 집)은 꼭짓점 법선이 면의 방향이다. 밝기의 바탕은 땅과 같고, 거기에 면이 해를 얼마나 마주 보는지만 더한다(FaceShade).
// 해가 오른쪽 조금 뒤에서 비추므로 앞벽은 해를 등진다. 그대로 두면 모형이 제 앞벽에 그림자를 드리워 앞면이 통째로 어두워지므로,
// 해를 등지거나 스치는 면은 그림자를 받지 않는다. 해를 받는 면(지붕·동쪽 벽)은 굴뚝·지붕창의 그림자를 그대로 받는다.
// 인물 재질(SpriteLit3D Figure)만 켜는 세 가지(2026-12-24, 낮의 그늘을 짙게 하면서):
// - _ShadeSunlight: 그늘에서도 받는 햇빛의 몫. 나무 그늘에 선 인물의 얼굴이 새까맣게 묻히지 않는다. 0이면 그늘에 하늘빛만 남는다.
// - _FigureStencil: 1이면 화면에 인물 표시(스텐실 1)를 남겨, 햇살(Sun Glare)과 땅에 띄운 효과(Sprite On Ground)가 그 자리를 덮지 않는다. 다른 것은 0을 적어 저보다 뒤에 있는 인물의 표시를 지운다.
// - _SkipOwnShadow: 제 그림자를 제 몸에 받지 않는다(2026-12-26). 해 쪽으로 돌려세운 그림자 판의 절반이 보이는 그림보다 해 쪽에 있어,
//   그대로 두면 폭이 넓은 몬스터의 얼굴에 톱니 모양 그늘이 걸린다. 나무나 다른 인물의 그늘은 그대로 받는다.
// 인물 재질의 키워드 _FIGURE(2026-12-28 사용자 요청 「또렷하게」, 「종이처럼 안 보이게」): 점의 경계만 화소 하나 폭으로 섞어 읽고(CrispDot),
// 해 쪽 가장자리에 빛을, 반대쪽과 발치에 그늘을 얹고(RoundOff), 둘레에 점 하나 폭의 외곽선을 두른다(OutlineColor). 모든 인물과 몬스터가 같다.
// 휴대폰 GPU를 아끼는 두 갈래(2026-11-23, 갤럭시 Z 플립4에서 GPU가 60fps를 넘겨서):
// - _SOLID: 구멍이 없는 바닥. 알파를 자르지 않아, 앞에 선 것에 가린 자리를 GPU가 칠하기 전에 버린다(알파를 자르는 셰이더는 칠해 봐야 안다).
//   재질의 순서(renderQueue)를 잔디·소품 뒤로 두어야 가린 자리를 안다(FieldSprites.MakeSolid).
// - _VERTEX_LIT: 잔디. 빛과 그림자를 화소가 아니라 꼭짓점에서 잰다. 포기 하나가 그림자의 번진 폭보다 작아 모습이 거의 같다.
// 노멀맵(_NORMALMAP, 2026-12-09 사용자 요청, 먼저 hillia 한 맵): 그림마다 DeepBump로 구운 노멀맵(Tools/HD2D/normal_maps.py)이 지금 법선을 기울이기만 한다.
// 노멀맵이 평평한 곳은 지금과 같은 밝기다. 세운 그림은 판을 땅에 눕혔을 때의 방향으로 기울인다(그림의 위쪽 = 북쪽): 법선이 땅 위쪽이라서다.
// 모형(_FACE_LIT)은 면의 방향을 기울이고, 땅 위쪽인 바탕 법선도 같은 만큼 돌린다. 잔디(_VERTEX_LIT)는 그림자를 꼭짓점에서 재고 해를 마주 보는 정도만 화소에서 고친다.
// 구름·나뭇잎 그늘(2026-12-27): 맵의 하늘(World.SkyMoods)이 땅을 지나가는 그늘 그림을 정하고, 해의 빛에만 곱한다(SkyShadeAt).
// 계산한 빛(2026-12-27 사용자 요청 「PixelCore를 사용해서 빛을 계산하고 자연스럽게」, 전역 스위치 _FORM_LIGHT, 맵의 하늘 World.SkyMood.FormLight가 켠다).
// PixelCore(github.com/xikhar/pixelcore, MIT)의 식을 이 필드의 입체에 맞춰 옮겼다: 빛 = 하늘빛(면이 하늘을 보는 만큼) + 해(면이 해를 마주 보는 만큼 × 그림자) + 볕 든 땅의 반사빛 + 등불.
// - 모형의 면은 땅의 밝기를 빌리지 않고 제 방향대로 받는다. 해를 등진 앞벽에는 하늘빛과 반사빛만 남는다.
// - 반사빛: 벽 앞 허공에 볕이 들면 그 앞의 땅도 볕을 받는다고 보고, 해의 빛깔로 벽을 데운다. 벽 앞 네 점의 그림자를 평균한다(PixelCore의 GI를 줄인 것. 한 점만 재면 지붕 그림자의 모양이 벽에 그대로 박힌다).
// - 등불: 볕 든 자리에서는 묻히고 그늘에서 산다. 면이 등불을 등지면 덜 받는다. 낮에는 넓고 옅게, 밤에는 불 가까이가 환하게 퍼진다(_FormLamp.a).
// - 불 켜진 창·벽등(_GlowMap)은 벽이 그늘져도 어두워지지 않는다. 받는 빛이 유리의 제 빛(GlassLight)보다 약하면 제 빛으로 둔다.
// - 그림자는 그림의 점마다 한 번만 재고 몇 단계로 끊는다. 그래서 그림자 가장자리도 도트다.
// 전역 스위치 _NORMAL_MAPS_OFF(World.NormalMaps)를 켜면 노멀맵을 읽지 않고 지금 법선 그대로 그린다(비교·성능 재기).
// 그림자: 세운 그림은 얇은 판이라 해가 옆에서 비추면 그림자가 실처럼 얇아진다. 그래서 그림자를 그릴 때만 판을 발밑(카드 메시는 카드마다 아랫변 가운데,
// TEXCOORD1)을 축으로 해 쪽을 보게 돌려세운다(재질의 _ShadowFacesSun). 화면에 보이는 그림은 그대로이고, 땅에는 해에서 본 온전한 실루엣이 진다.
// 둥근 것(인물·나무·바위·잎 덩어리)만 그렇게 하고, 가로로 긴 담·집·성문은 돌리면 그림자가 엉뚱하게 길어지므로 제 방향 그대로 그림자를 드리운다.
Shader "MiniPandoras/Sprite Lit 3D"
{
    Properties
    {
        _MainTex ("Sprite Texture", 2D) = "white" {}
        _Cutoff ("Alpha Cutoff", Range(0, 1)) = 0.5
        [Toggle] _ShadowFacesSun ("Shadow Faces Sun", Float) = 1
        _ShadeSunlight ("Sunlight Left In Shade", Range(0, 1)) = 0
        [Toggle] _SkipOwnShadow ("Skip Own Shadow", Float) = 0
        _GrazingSun ("Faces Turned Less Than This Take No Shadow", Range(0, 1)) = 0.1
        [IntRange] _FigureStencil ("Figure Stencil", Range(0, 1)) = 0
        _Roundness ("Figure Edge Light And Shade", Range(0, 1)) = 0
        _OutlineSunny ("Figure Outline Toward The Sun", Color) = (1, 1, 1, 1)
        _OutlineShady ("Figure Outline Away From The Sun", Color) = (0, 0, 0, 1)
        [NoScaleOffset] _NormalMap ("Normal Map", 2D) = "bump" {}
        [NoScaleOffset] _GlowMap ("Lit Glass", 2D) = "black" {}
        [HideInInspector] _Color ("Tint", Color) = (1,1,1,1)
        [HideInInspector] _RendererColor ("RendererColor", Color) = (1,1,1,1)
        [HideInInspector] _AlphaTex ("External Alpha", 2D) = "white" {}
        [HideInInspector] _EnableExternalAlpha ("Enable External Alpha", Float) = 0
    }

    HLSLINCLUDE
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

    TEXTURE2D(_MainTex);
    SAMPLER(sampler_MainTex);
    // 스프라이트는 그림마다 보조 텍스처(_NormalMap)로 받는다(FieldSprites.AttachNormalMap). 메시는 재질에 있다.
    TEXTURE2D(_NormalMap);
    SAMPLER(sampler_NormalMap);
    // 모형 그림에서 불 켜진 유리만 흰 가림 그림(picture_model.py의 models_glow.png). 없으면 검다.
    TEXTURE2D(_GlowMap);
    SAMPLER(sampler_GlowMap);

    CBUFFER_START(UnityPerMaterial)
        float4 _MainTex_ST;
        half4 _Color;
        half _Cutoff;
        half _ShadowFacesSun;
        half _ShadeSunlight;
        half _SkipOwnShadow;
        half _GrazingSun;
        half _Roundness;
        half4 _OutlineSunny;
        half4 _OutlineShady;
    CBUFFER_END

    // 땅의 위쪽. 맵은 XY 평면에 깔리고 높이는 -Z 쪽이다(World.Upright).
    static const float3 GroundUp = float3(0, 0, -1);

    // 땅을 지나가는 구름·나뭇잎 그늘(World.AmbientLight가 채운다). xy: 옮겨 간 만큼, z: 한 칸이 그림의 몇 분의 몇인지, w: 그늘에서 줄어드는 햇빛의 몫(0이면 그늘이 없다).
    TEXTURE2D(_SkyShadeMap);
    SAMPLER(sampler_SkyShadeMap);
    float4 _SkyShade;

    // 불 켜진 유리가 내는 제 빛. 볕 든 벽과 비슷한 밝기다. 이보다 세면 창이 하얗게 타고 눈이 부시다.
    static const half3 GlassLight = half3(1.14, 1.05, 0.92);

    // 계산한 빛(World.AmbientLight가 채운다). rgb: 볕 든 땅이 벽에 되비추는 빛, a: 옆을 보는 면에 남는 하늘빛의 몫.
    half4 _FormBounce;
    // rgb: 등불에 덧입히는 빛깔, a: 밤의 깊이(낮 0, 온전한 밤 1).
    half4 _FormLamp;

    // 그 점에 닿는 햇빛의 몫. 그늘은 햇빛을 따라 내려오므로, 높은 곳은 햇빛이 땅에 닿을 자리의 그늘을 받는다(세운 그림과 그 발밑 땅이 함께 어두워진다).
    half SkyShadeAt(float3 positionWS, float3 toSun)
    {
        float2 ground = positionWS.xy + toSun.xy * (positionWS.z / max(dot(toSun, GroundUp), 0.2));
        return 1 - _SkyShade.w * SAMPLE_TEXTURE2D_LOD(_SkyShadeMap, sampler_SkyShadeMap, ground * _SkyShade.z - _SkyShade.xy, 0).r;
    }

    float3 SpritePositionWS(float3 positionOS)
    {
        #if defined(_CARD_MESH)
            return TransformObjectToWorld(positionOS);
        #else
            return TransformObjectToWorld(float3(positionOS.xy * unity_SpriteProps.xy, positionOS.z));
        #endif
    }

    // 판을 축(pivotWS) 둘레로 땅의 위쪽을 축 삼아 돌려, 판의 가로 방향이 해의 가로 방향과 직각이 되게 한다(판이 해를 마주 본다).
    float3 FaceTheLight(float3 positionWS, float3 pivotWS, float3 toLight)
    {
        float3 up = GroundUp;
        float3 lightAcross = toLight - dot(toLight, up) * up;
        float3 rightWS = TransformObjectToWorldDir(float3(1, 0, 0));
        float3 rightAcross = rightWS - dot(rightWS, up) * up;
        if (dot(lightAcross, lightAcross) < 1e-4 || dot(rightAcross, rightAcross) < 1e-4)
        {
            return positionWS;
        }

        float3 target = normalize(cross(up, normalize(lightAcross)));
        rightAcross = normalize(rightAcross);
        // 판이 뒤집혀 보이지 않게, 지금 가로 방향에 가까운 쪽으로 돈다.
        target *= dot(target, rightAcross) >= 0 ? 1 : -1;
        float cosine = dot(rightAcross, target);
        float sine = dot(cross(rightAcross, target), up);
        float3 offset = positionWS - pivotWS;
        offset = offset * cosine + cross(up, offset) * sine + up * dot(up, offset) * (1 - cosine);
        return pivotWS + offset;
    }

    // 그림의 한 점에서 해 쪽으로 제 그림자 판까지의 거리. 음수면 판이 뒤에 있어 저를 가리지 않는다.
    float OwnShadowDistance(float3 positionWS, float3 toSun)
    {
        float3 pivotWS = TransformObjectToWorld(float3(0, 0, 0));
        float3 board = FaceTheLight(TransformObjectToWorldDir(float3(0, 0, 1)), float3(0, 0, 0), toSun);
        float facing = dot(toSun, board);
        return abs(facing) < 0.05 ? 0 : dot(pivotWS - positionWS, board) / facing;
    }

    half4 SpriteColor(half4 vertexColor)
    {
        #if defined(_CARD_MESH)
            return vertexColor * _Color;
        #else
            return vertexColor * _Color * unity_SpriteColor;
        #endif
    }

    float3 SpriteNormalWS(float3 normalOS)
    {
        #if defined(_CARD_MESH) && !defined(_FACE_LIT)
            return TransformObjectToWorldNormal(normalOS);
        #else
            return GroundUp;
        #endif
    }

    // 면의 밝기. 해를 등질수록 0.6까지 어둡고 마주 볼수록 1.15까지 밝다. 해를 스치는 앞벽은 그림에 칠한 밝기 그대로다.
    half FaceShade(half facing)
    {
        const half fullyTurned = 0.7;
        return facing < 0 ? lerp(1.0h, 0.6h, saturate(-facing / fullyTurned)) : lerp(1.0h, 1.15h, saturate(facing / fullyTurned));
    }

    // 조종하는 인물의 얼굴 자리(xyz)와, 그 앞을 가린 것을 아주 지우는 반지름(w, 칸. 0이면 없다). World.KeepInSight가 채운다.
    float4 _ClearFace;

    // 비쳐 보이는 것이 얼굴 앞에서 남는 몫. 점무늬가 얼굴을 덮으면 표정이 읽히지 않는다.
    half LeftBeforeFace(float4 positionCS)
    {
        float4 face = TransformWorldToHClip(_ClearFace.xyz);
        // 얼굴보다 뒤에 있는 것과 그 몸 자신(맞고 깜빡일 때)은 그대로 둔다.
        if (_ClearFace.w <= 0 || positionCS.w > face.w - 0.2)
        {
            return 1;
        }

        float2 facePixel = ComputeNormalizedDeviceCoordinates(_ClearFace.xyz, UNITY_MATRIX_VP) * _ScaledScreenParams.xy;
        float tilesPerPixel = 2 * face.w / (abs(UNITY_MATRIX_P._m11) * _ScaledScreenParams.y);
        return smoothstep(_ClearFace.w, _ClearFace.w * 2.5, length(positionCS.xy - facePixel) * tilesPerPixel);
    }

    // 4×4 바이어 격자. 덮는 정도(알파)가 낮을수록 더 많은 화소를 지운다.
    void ClipSprite(half textureAlpha, half rendererAlpha, float4 positionCS)
    {
        #if !defined(_SOLID)
            clip(textureAlpha - _Cutoff);
            static const float bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
            uint2 cell = uint2(positionCS.xy) % 4;
            rendererAlpha *= rendererAlpha < 0.99 ? LeftBeforeFace(positionCS) : 1;
            clip(rendererAlpha - (bayer[cell.y * 4 + cell.x] + 0.5) / 16.0);
        #endif
    }
    #if defined(_FIGURE)
        // 점의 크기로 센 그림 자리.
        float2 DotsAt(float2 uv)
        {
            uint width, height;
            _MainTex.GetDimensions(width, height);
            return uv * float2(width, height);
        }

        // 점의 경계만 화면 화소 하나 폭으로 섞고 점 안쪽은 한 색으로 읽는다. 텍스처의 부드러운 거름(Bilinear)을 그대로 쓰면 점 하나가 화소 1.3개쯤인 화면에서 그림 전체가 번지고,
        // 점 그대로(Point) 읽으면 어떤 점은 한 화소, 어떤 점은 두 화소가 되어 걸을 때 자글거린다.
        half4 CrispDot(float2 at, float2 dotsPerPixel)
        {
            uint width, height;
            _MainTex.GetDimensions(width, height);
            // 외곽선 자리로 넓힌 판(MakeRoomForOutline)은 그림 밖까지 읽는다. 그림 밖은 비어 있다.
            half inside = all(at > 0) && all(at < float2(width, height)) ? 1 : 0;
            float2 edge = floor(at + 0.5);
            at = edge + clamp((at - edge) / clamp(dotsPerPixel, 1e-4, 1), -0.5, 0.5);
            return SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, at / float2(width, height), 0) * inside;
        }
    #endif
    ENDHLSL

    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Stencil
            {
                Ref [_FigureStencil]
                WriteMask 1
                Pass Replace
            }

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #pragma shader_feature_local _CARD_MESH
            #pragma shader_feature_local _FACE_LIT
            #pragma shader_feature_local_fragment _RECEIVE_SHADOWS_OFF
            #pragma shader_feature_local_fragment _SOLID
            #pragma shader_feature_local _VERTEX_LIT
            #pragma shader_feature_local _NORMALMAP
            #pragma shader_feature_local _FIGURE
            #pragma dynamic_branch _ _NORMAL_MAPS_OFF
            #pragma dynamic_branch _ _FORM_LIGHT
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile _ _SHADOWS_SOFT
            #pragma multi_compile _ _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float3 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                float3 normalOS : NORMAL;
                #if defined(_NORMALMAP)
                    float4 tangentOS : TANGENT;
                #endif
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                half fogFactor : TEXCOORD2;
                #if defined(_VERTEX_LIT)
                    half3 light : TEXCOORD1;
                #else
                    float3 positionWS : TEXCOORD1;
                    #if !defined(_CARD_MESH)
                        float ownShadow : TEXCOORD8;
                    #endif
                #endif
                #if !defined(_VERTEX_LIT) || defined(_NORMALMAP)
                    half3 normalWS : TEXCOORD3;
                #endif
                #if defined(_FACE_LIT)
                    half3 faceWS : TEXCOORD4;
                #endif
                #if defined(_NORMALMAP)
                    // 노멀맵의 오른쪽(빨강)과 위쪽(초록)이 가리키는 월드 방향. 셋째 축은 normalWS(모형은 faceWS)다.
                    half3 tangentWS : TEXCOORD5;
                    half3 bitangentWS : TEXCOORD6;
                    #if defined(_VERTEX_LIT)
                        half3 sunLight : TEXCOORD7;
                    #endif
                #endif
            };

            #if defined(_VERTEX_LIT)
                // UniversalFragmentBlinnPhong에서 반짝임을 뺀 것과 같은 빛: 둘레 빛 + 해(그림자) + 등불.
                half3 LightAt(float3 positionWS, half3 normalWS)
                {
                    half3 light = SampleSH(normalWS);
                    Light sun = GetMainLight(TransformWorldToShadowCoord(positionWS), positionWS, half4(1, 1, 1, 1));
                    light += LightingLambert(sun.color * (sun.distanceAttenuation * sun.shadowAttenuation * SkyShadeAt(positionWS, sun.direction)), sun.direction, normalWS);
                    #if defined(_ADDITIONAL_LIGHTS) && !USE_CLUSTER_LIGHT_LOOP
                        uint count = GetAdditionalLightsCount();
                        for (uint i = 0u; i < count; i++)
                        {
                            Light lamp = GetAdditionalLight(i, positionWS);
                            light += LightingLambert(lamp.color * lamp.distanceAttenuation, lamp.direction, normalWS);
                        }
                    #endif
                    return light;
                }
            #endif

            #if !defined(_VERTEX_LIT)
                // UniversalFragmentBlinnPhong과 같은 빛(반짝임 없음)에, 해에만 구름 그늘을 곱한다.
                half3 LightOn(InputData inputData, SurfaceData surface)
                {
                    half4 shadowMask = CalculateShadowMask(inputData);
                    AmbientOcclusionFactor occlusion = CreateAmbientOcclusionFactor(inputData, surface);
                    Light sun = GetMainLight(inputData, shadowMask, occlusion);
                    half3 light = inputData.bakedGI;
                    light += LightingLambert(sun.color * (sun.distanceAttenuation * sun.shadowAttenuation * SkyShadeAt(inputData.positionWS, sun.direction)), sun.direction, inputData.normalWS);
                    #if defined(_ADDITIONAL_LIGHTS)
                        uint count = GetAdditionalLightsCount();
                        LIGHT_LOOP_BEGIN(count)
                            Light lamp = GetAdditionalLight(lightIndex, inputData, shadowMask, occlusion);
                            light += LightingLambert(lamp.color * (lamp.distanceAttenuation * lamp.shadowAttenuation), lamp.direction, inputData.normalWS);
                        LIGHT_LOOP_END
                    #endif
                    return light;
                }
            #endif

            #if !defined(_VERTEX_LIT)
                // 그 화소가 든 점(그림의 텍셀)의 한가운데가 놓인 자리. 여기서 빛을 재면 점 하나가 한 가지 빛을 받는다.
                float3 DotCentre(float3 positionWS, float2 uv)
                {
                    uint width, height;
                    _MainTex.GetDimensions(width, height);
                    float2 at = uv * float2(width, height);
                    float2 across = ddx(at);
                    float2 down = ddy(at);
                    float area = across.x * down.y - across.y * down.x;
                    float2 miss = floor(at) + 0.5 - at;
                    float2 steps = float2(down.y * miss.x - down.x * miss.y, across.x * miss.y - across.y * miss.x) / (abs(area) < 1e-6 ? 1e-6 : area);
                    // 화면과 거의 나란히 스치는 면에서는 몇 화소 떨어진 점까지 튀므로 멈춘다.
                    return positionWS + ddx(positionWS) * clamp(steps.x, -6, 6) + ddy(positionWS) * clamp(steps.y, -6, 6);
                }

                // 그림자의 단계. 번진 가장자리를 셋으로 끊는다.
                half StepShadow(half shadow)
                {
                    return round(shadow * 3) / 3;
                }

                // 그 자리에 닿는 햇빛의 몫(그림자 × 구름 그늘).
                half SunReaching(float4 shadowCoord, float3 positionWS, float3 toSun)
                {
                    half shadow = shadowCoord.z >= 1 ? 1 : MainLightRealtimeShadow(shadowCoord);
                    return StepShadow(lerp(shadow, 1, GetMainLightShadowFade(positionWS))) * SkyShadeAt(positionWS, toSun);
                }

                #if defined(_FACE_LIT)
                    // 그 허공에 볕이 드는지. 그늘 지도를 한 번만 읽는다(부드러운 그림자는 여러 번 읽는다).
                    half SunInAir(float3 positionWS)
                    {
                        #if defined(MAIN_LIGHT_CALCULATE_SHADOWS) && !defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                            float4 coord = TransformWorldToShadowCoord(positionWS);
                            half lit = SAMPLE_TEXTURE2D_SHADOW(_MainLightShadowmapTexture, sampler_LinearClampCompare, coord.xyz);
                            return BEYOND_SHADOW_FAR(coord) ? 1 : lit;
                        #else
                            return 1;
                        #endif
                    }

                    // 벽 앞의 땅이 받는 볕의 몫. 가까운 데서 먼 데까지 좌우로 흩어 넷을 재어 고르므로, 한 그림자의 모양이 벽에 비치지 않는다.
                    half SunOnGroundBefore(float3 positionWS, half3 normalWS, float3 toSun)
                    {
                        float3 aside = cross(normalWS, GroundUp);
                        half lit = SunInAir(positionWS + normalWS * 0.7 - aside * 0.8)
                            + SunInAir(positionWS + normalWS * 1.5 + aside * 1.1)
                            + SunInAir(positionWS + normalWS * 2.6 - aside * 1.7)
                            + SunInAir(positionWS + normalWS * 3.8 + aside * 0.4);
                        return lit * 0.25 * SkyShadeAt(positionWS + normalWS * 2, toSun);
                    }
                #endif

                // 계산한 빛. normalWS: 이 점이 보는 쪽, solid: 부피가 있는 면이면 1(옆을 보면 하늘을 덜 받고 땅의 반사빛을 받는다).
                half3 FormLight(InputData inputData, SurfaceData surface, half3 normalWS, half solid)
                {
                    const half wrap = 0.12;
                    half3 toSun = _MainLightPosition.xyz;
                    half reach = SunReaching(inputData.shadowCoord, inputData.positionWS, toSun);
                    half facing = saturate((dot(normalWS, toSun) + wrap * solid) / (1 + wrap * solid));
                    half3 light = _MainLightColor.rgb * (reach * facing);

                    half openness = saturate(dot(normalWS, GroundUp) * 0.5 + 0.5);
                    light += SampleSH(normalWS) * lerp(1, lerp(_FormBounce.a, 1, openness), solid);
                    #if defined(_FACE_LIT)
                        light += _FormBounce.rgb * ((1 - openness) * 2 * SunOnGroundBefore(inputData.positionWS, normalWS, toSun));
                    #endif

                    #if defined(_ADDITIONAL_LIGHTS)
                        // 볕이 센 자리에서는 등불이 묻힌다.
                        half room = 1 - 0.8 * reach * facing;
                        #if !defined(_CARD_MESH)
                            // 세운 그림(인물·소품)은 카메라 쪽(남쪽)을 본다. 등불이 앞에 있으면 밝고 뒤에 있으면 어둡다. 누운 그림은 땅과 같다.
                            half standing = abs(TransformObjectToWorldDir(float3(0, 1, 0)).z);
                        #else
                            half standing = 0;
                        #endif
                        uint count = GetAdditionalLightsCount();
                        LIGHT_LOOP_BEGIN(count)
                            Light lamp = GetAdditionalLight(lightIndex, inputData.positionWS);
                            half turned = saturate(dot(normalWS, lamp.direction));
                            turned = lerp(turned, turned * 0.7 + 0.3, solid);
                            turned = standing > 0.5 ? 0.6 - 0.4 * lamp.direction.y : turned;
                            // 가운데가 하얗게 타지 않고 가장자리까지 옅게 퍼진다(거리의 제곱으로 줄면 화로 밑만 밝다).
                            // 밤에는 덜 누르고 덜 퍼뜨린다. 어두운 데서는 불 가까이가 환해야 불빛으로 보인다.
                            half pool = (6 - 3 * _FormLamp.a) * lamp.distanceAttenuation / (1 + (5 - 4.6 * _FormLamp.a) * lamp.distanceAttenuation);
                            light += lamp.color * _FormLamp.rgb * (pool * room * turned);
                        LIGHT_LOOP_END
                    #endif
                    return light;
                }
            #endif

            #if defined(_NORMALMAP)
                // 노멀맵의 오른쪽·위쪽이 가리키는 월드 방향.
                // 메시(카드·모형)는 들여오기가 꼭짓점마다 적은 탄젠트를 쓴다(CardBatch, ModelSheet). 위쪽은 메시 법선과 탄젠트에 직각이다.
                // 스프라이트는 탄젠트가 없어 물체 축에서 만든다. 법선이 늘 땅 위쪽이므로 오른쪽은 물체의 x축을 땅에 눕힌 방향, 위쪽은 거기에 직각인 북쪽이다.
                // 세운 판을 발밑 축으로 땅에 눕혔을 때와 같아서, 그림 위쪽을 향한 면(바위 윗부분)은 북쪽을 향한 면으로 비친다.
                void PictureAxes(Attributes input, out half3 tangentWS, out half3 bitangentWS)
                {
                    #if defined(_CARD_MESH)
                        tangentWS = TransformObjectToWorldDir(input.tangentOS.xyz);
                        bitangentWS = cross(TransformObjectToWorldNormal(input.normalOS), tangentWS) * (input.tangentOS.w * GetOddNegativeScale());
                    #else
                        float3 right = TransformObjectToWorldDir(float3(1, 0, 0));
                        right = normalize(right - dot(right, GroundUp) * GroundUp);
                        // 좌우·위아래 뒤집기(unity_SpriteProps)는 그림 방향만 뒤집는다.
                        tangentWS = right * unity_SpriteProps.x;
                        bitangentWS = cross(right, GroundUp) * (unity_SpriteProps.y * GetOddNegativeScale());
                    #endif
                }

                // 그 그림 점의 노멀맵(그림 공간: x 오른쪽, y 위쪽, z 그림에서 나오는 쪽).
                half3 PictureNormal(float2 uv)
                {
                    return UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, uv));
                }

                // 그림 공간의 노멀맵을 축(tangent, bitangent, normal)으로 월드에 놓는다. 평평한 곳(0, 0, 1)은 normal 그대로다.
                half3 Bend(half3 pictureNormal, half3 tangentWS, half3 bitangentWS, half3 normalWS)
                {
                    return normalize(TransformTangentToWorld(pictureNormal, half3x3(tangentWS, bitangentWS, normalWS)));
                }

                // from을 to로 돌리는 회전을 v에도 똑같이 준다(로드리게스 회전). from과 to가 거의 같을 때(노멀맵이 조금 기울인 면) 쓴다.
                float3 RotateLike(float3 v, float3 from, float3 to)
                {
                    float3 axis = cross(from, to);
                    float cosine = dot(from, to);
                    return v * cosine + cross(axis, v) + axis * (dot(axis, v) / (1 + cosine));
                }

                #if defined(_VERTEX_LIT)
                    // 해가 비추는 빛(그림자까지). 노멀맵이 해를 마주 보는 정도를 바꾼 만큼을 화소에서 더한다.
                    half3 SunLightAt(float3 positionWS)
                    {
                        Light sun = GetMainLight(TransformWorldToShadowCoord(positionWS), positionWS, half4(1, 1, 1, 1));
                        return sun.color * (sun.distanceAttenuation * sun.shadowAttenuation * SkyShadeAt(positionWS, sun.direction));
                    }
                #endif
            #endif

            #if defined(_FIGURE)
                // 몬스터 그림은 몸이 그림 끝에 닿아 있어 외곽선을 그릴 여백이 없다. 판을 기준 점(64분의 1칸) 하나만큼 사방으로 넓힌다.
                // 잘라 만든 그림(무릎 꿇기)의 잘린 쪽은 몸이 이어지는 자리라 넓히지 않는다. 점이 더 고운 옛 그림은 전체가 1%쯤 늘어날 뿐이라 따로 재지 않는다.
                void MakeRoomForOutline(inout float3 positionOS, inout float2 uv)
                {
                    uint width, height;
                    _MainTex.GetDimensions(width, height);
                    float2 outward = float2(uv > 0.999) - float2(uv < 0.001);
                    positionOS.xy += outward / 64;
                    uv += outward / float2(width, height);
                }

                // 기준 점(1.6cm) 하나가 이 그림의 점 몇 개인지. 거의 1이고, 점이 더 고운 옛 그림(방망이 공격, 0.5cm)만 3쯤이다.
                float DotOfStandardSize(float2 at, float3 positionWS)
                {
                    float dotsPerTile = length(ddx(at)) / max(length(ddx(positionWS)), 1e-6) * length(unity_ObjectToWorld._m00_m10_m20);
                    return dotsPerTile / 64;
                }

                bool TouchesFigure(float2 at, float width, float2 dotsPerPixel)
                {
                    half sides = max(CrispDot(at + float2(width, 0), dotsPerPixel).a, CrispDot(at - float2(width, 0), dotsPerPixel).a);
                    half ends = max(CrispDot(at + float2(0, width), dotsPerPixel).a, CrispDot(at - float2(0, width), dotsPerPixel).a);
                    return max(sides, ends) >= _Cutoff;
                }

                half Empty(float2 at)
                {
                    return CrispDot(at, 1).a < _Cutoff ? 1 : 0;
                }

                // 그림의 가로세로로 본 해의 방향. 좌우로 뒤집힌 그림은 가로가 반대다.
                float2 SunAcrossPicture(float3 toSun)
                {
                    float2 sun = float2(dot(toSun, TransformObjectToWorldDir(float3(1, 0, 0))) * unity_SpriteProps.x, dot(toSun, TransformObjectToWorldDir(float3(0, 1, 0))));
                    return sun / max(length(sun), 1e-4);
                }

                // 해 쪽 외곽선은 밝고 반대쪽은 어둡다. 한 가지 밝은 색으로 두르면 오려 붙인 스티커처럼 보인다.
                half3 OutlineColor(float2 at, float width, float2 sun)
                {
                    half sunny = Empty(at + sun * width * 1.1) * (1 - Empty(at - sun * width * 1.1));
                    return lerp(_OutlineShady.rgb, _OutlineSunny.rgb, sunny);
                }

                // 얇은 판인 인물을 둥글어 보이게 한다: 해 쪽 가장자리 한 점에는 빛이 걸리고, 해를 등진 쪽과 발치는 어둡다. 점마다 한 값이라 도트가 뭉개지지 않는다.
                half3 RoundOff(half3 color, half3 albedo, float2 at, float width, float2 sun, half3 sunlight)
                {
                    at = floor(at) + 0.5;
                    half rim = Empty(at + sun * width * 1.1);
                    float2 away = normalize(float2(-sun.x, -sun.y * 0.4)) * width;
                    half shade = (Empty(at + away * 1.5) + Empty(at + away * 4) + Empty(at + away * 7)) / 3 * (1 - rim);
                    half feet = saturate(1 - at.y / (width * 48));
                    color *= 1 - _Roundness * (0.45 * shade + 0.25 * feet);
                    return color + _Roundness * rim * sunlight * (albedo * 0.5 + 0.12);
                }
            #endif

            Varyings Vertex(Attributes input)
            {
                Varyings output;
                #if defined(_FIGURE)
                    MakeRoomForOutline(input.positionOS, input.uv);
                #endif
                float3 positionWS = SpritePositionWS(input.positionOS);
                half3 normalWS = SpriteNormalWS(input.normalOS);
                output.positionCS = TransformWorldToHClip(positionWS);
                output.uv = input.uv;
                output.color = SpriteColor(input.color);
                output.fogFactor = ComputeFogFactor(output.positionCS.z);
                #if defined(_VERTEX_LIT)
                    output.light = LightAt(positionWS, normalWS);
                #else
                    output.positionWS = positionWS;
                    #if !defined(_CARD_MESH)
                        output.ownShadow = OwnShadowDistance(positionWS, _MainLightPosition.xyz);
                    #endif
                #endif
                #if !defined(_VERTEX_LIT) || defined(_NORMALMAP)
                    output.normalWS = normalWS;
                #endif
                #if defined(_FACE_LIT)
                    output.faceWS = TransformObjectToWorldNormal(input.normalOS);
                #endif
                #if defined(_NORMALMAP)
                    PictureAxes(input, output.tangentWS, output.bitangentWS);
                    #if defined(_VERTEX_LIT)
                        output.sunLight = SunLightAt(positionWS);
                    #endif
                #endif
                return output;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                #if defined(_FIGURE)
                    float2 at = DotsAt(input.uv);
                    float2 dotsPerPixel = fwidth(at);
                    float standardDot = DotOfStandardSize(at, input.positionWS);
                    half4 texel = CrispDot(at, dotsPerPixel);
                    bool outline = false;
                    [branch]
                    if (texel.a < _Cutoff)
                    {
                        outline = TouchesFigure(at, standardDot, dotsPerPixel);
                        texel.a = outline ? 1 : 0;
                    }
                #else
                    half4 texel = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv);
                #endif
                ClipSprite(texel.a, input.color.a, input.positionCS);

                #if defined(_VERTEX_LIT)
                    half3 light = input.light;
                    #if defined(_NORMALMAP)
                        if (!_NORMAL_MAPS_OFF)
                        {
                            half3 normalWS = normalize(input.normalWS);
                            half3 bent = Bend(PictureNormal(input.uv), input.tangentWS, input.bitangentWS, normalWS);
                            half3 toSun = _MainLightPosition.xyz;
                            light += input.sunLight * (saturate(dot(bent, toSun)) - saturate(dot(normalWS, toSun)));
                        }
                    #endif
                    return half4(MixFog(texel.rgb * input.color.rgb * light, input.fogFactor), 1);
                #else

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.positionCS = input.positionCS;
                inputData.normalWS = normalize(input.normalWS);
                inputData.viewDirectionWS = GetWorldSpaceNormalizeViewDir(input.positionWS);
                if (_FORM_LIGHT)
                {
                    inputData.positionWS = DotCentre(input.positionWS, input.uv);
                }

                float3 shadowedAt = inputData.positionWS;
                #if !defined(_CARD_MESH)
                    // 제 그림자 판 바로 앞(해 쪽)에서 그림자를 잰다. 햇빛을 따라 옮기므로 그보다 멀리서 드리운 그늘은 그대로다.
                    const float clearOfBoard = 0.1;
                    shadowedAt += _MainLightPosition.xyz * (_SkipOwnShadow * (max(0, input.ownShadow) + clearOfBoard));
                #endif
                inputData.shadowCoord = TransformWorldToShadowCoord(shadowedAt);
                inputData.fogCoord = input.fogFactor;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                inputData.shadowMask = half4(1, 1, 1, 1);

                SurfaceData surface = (SurfaceData)0;
                surface.albedo = texel.rgb * input.color.rgb;
                surface.alpha = 1;
                surface.occlusion = 1;

                #if defined(_FACE_LIT)
                    // 면의 꼭짓점 순서는 정해져 있지 않다. 보이는 쪽이 바깥이다.
                    // 둥근 겉은 방향을 이웃 면과 섞어 두어, 가장자리에서는 보이는 면인데도 방향이 뒤로 넘어간다. 그래서 섞은 방향이 아니라 면 자체가 보는 쪽으로 가른다.
                    half3 face = normalize(input.faceWS);
                    float3 flat = cross(ddx(input.positionWS), ddy(input.positionWS));
                    flat *= dot(flat, inputData.viewDirectionWS) < 0 ? -1 : 1;
                    face *= dot(face, flat) < 0 ? -1 : 1;
                    half3 shadedFace = face;
                    #if defined(_NORMALMAP)
                        if (!_NORMAL_MAPS_OFF)
                        {
                            // 면의 방향을 노멀맵만큼 기울이고, 땅 위쪽인 바탕 법선도 같은 만큼 돌린다.
                            shadedFace = Bend(PictureNormal(input.uv), input.tangentWS, input.bitangentWS, face);
                            inputData.normalWS = RotateLike(inputData.normalWS, face, shadedFace);
                        }
                    #endif
                    if (_FORM_LIGHT)
                    {
                        // 모형은 둥근 것도 몇 면으로 깎여 있어, 제 면의 그림자가 톱니로 지지 않게 면 앞으로 한 뼘 나와서 잰다.
                        inputData.shadowCoord = TransformWorldToShadowCoord(inputData.positionWS + face * 0.16);
                    }
                    else
                    {
                        surface.albedo *= FaceShade(dot(shadedFace, _MainLightPosition.xyz));
                    }

                    // 그림자를 받을지는 기울이기 전의 면으로 정한다. 기운 면으로 정하면 해를 거의 옆으로 받는 면에서 화소마다 그림자가 켜졌다 꺼졌다 한다.
                    // 울퉁불퉁한 벼랑은 면마다 조금씩 달라 이 값을 높여 쓴다(MapTerrain). 낮으면 스치는 면 몇 장만 제 그늘에 들어 톱니처럼 보인다.
                    if (dot(face, _MainLightPosition.xyz) < _GrazingSun)
                    {
                        // URP는 그림자 지도 범위 밖(z가 1 이상)이면 그림자가 없다고 본다.
                        inputData.shadowCoord.z = 1;
                    }
                #elif defined(_NORMALMAP)
                    if (!_NORMAL_MAPS_OFF)
                    {
                        inputData.normalWS = Bend(PictureNormal(input.uv), input.tangentWS, input.bitangentWS, inputData.normalWS);
                    }
                #endif

                inputData.bakedGI = SampleSH(inputData.normalWS);
                half3 lightOn;
                if (_FORM_LIGHT)
                {
                    #if defined(_FACE_LIT)
                        lightOn = FormLight(inputData, surface, shadedFace, 1);
                        // 가림 그림은 색 그림의 절반 크기다. 색이 창틀·돌과 섞이는 가장자리 반 점에서 빛도 함께 줄여야 둘레에 밝은 테가 생기지 않는다.
                        half glass = saturate(SAMPLE_TEXTURE2D(_GlowMap, sampler_GlowMap, input.uv).r * 4 - 2);
                        lightOn = max(lightOn, glass * GlassLight);
                    #else
                        lightOn = FormLight(inputData, surface, inputData.normalWS, 0);
                    #endif
                }
                else
                {
                    lightOn = LightOn(inputData, surface);
                }

                half4 color = half4(surface.albedo * lightOn, 1);
                #if !defined(_CARD_MESH)
                    half3 shadeLight = inputData.bakedGI + LightingLambert(_MainLightColor.rgb * _ShadeSunlight, _MainLightPosition.xyz, inputData.normalWS);
                    color.rgb = max(color.rgb, surface.albedo * shadeLight);
                #endif
                #if defined(_FIGURE)
                    float2 sun = SunAcrossPicture(_MainLightPosition.xyz);
                    [branch]
                    if (outline)
                    {
                        color.rgb = OutlineColor(at, standardDot, sun);
                    }
                    else
                    {
                        half reach = max(MainLightRealtimeShadow(inputData.shadowCoord), _ShadeSunlight);
                        color.rgb = RoundOff(color.rgb, surface.albedo, at, standardDot, sun, _MainLightColor.rgb * reach);
                    }
                #endif
                color.rgb = MixFog(color.rgb, inputData.fogCoord);
                return color;
                #endif
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #pragma shader_feature_local _CARD_MESH
            #pragma shader_feature_local _FACE_LIT
            #pragma shader_feature_local_fragment _SOLID
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;
            float3 _LightPosition;

            struct Attributes
            {
                float3 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                float3 pivotOS : TEXCOORD1;
                half4 color : COLOR;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            Varyings Vertex(Attributes input)
            {
                Varyings output;
                // 그림자를 그릴 때는 스프라이트의 뒤집기(unity_SpriteProps)와 색(unity_SpriteColor)이 채워지지 않아, 그대로 쓰면 그림자가 사라지거나 늘어난다.
                float3 positionWS = TransformObjectToWorld(input.positionOS);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                    float3 toLight = normalize(_LightPosition - positionWS);
                #else
                    float3 toLight = _LightDirection;
                    #if defined(_CARD_MESH)
                        float3 pivotWS = TransformObjectToWorld(input.pivotOS);
                    #else
                        float3 pivotWS = TransformObjectToWorld(float3(0, 0, 0));
                    #endif
                    if (_ShadowFacesSun > 0.5)
                    {
                        positionWS = FaceTheLight(positionWS, pivotWS, toLight);
                    }
                #endif
                output.positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, SpriteNormalWS(input.normalOS), toLight));
                output.positionCS = ApplyShadowClamping(output.positionCS);
                output.uv = input.uv;
                output.color = input.color;
                return output;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                ClipSprite(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv).a, input.color.a, input.positionCS);
                return 0;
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
            #pragma shader_feature_local _CARD_MESH
            #pragma shader_feature_local_fragment _SOLID

            struct Attributes
            {
                float3 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            Varyings Vertex(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformWorldToHClip(SpritePositionWS(input.positionOS));
                output.uv = input.uv;
                output.color = SpriteColor(input.color);
                return output;
            }

            half Fragment(Varyings input) : SV_Target
            {
                ClipSprite(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv).a, input.color.a, input.positionCS);
                return input.positionCS.z;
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
            #pragma shader_feature_local _CARD_MESH
            #pragma shader_feature_local_fragment _SOLID

            struct Attributes
            {
                float3 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            Varyings Vertex(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformWorldToHClip(SpritePositionWS(input.positionOS));
                output.uv = input.uv;
                output.color = SpriteColor(input.color);
                return output;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                ClipSprite(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv).a, input.color.a, input.positionCS);
                return half4(NormalizeNormalPerPixel(GroundUp), 0);
            }
            ENDHLSL
        }
    }
}
