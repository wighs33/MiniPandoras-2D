using System.Collections.Generic;
using MiniPandoras.Characters;
using MiniPandoras.Combat;
using MiniPandoras.World;
using TMPro;
using UnityEngine;
using static MiniPandoras.World.MapCoordinates;

namespace MiniPandoras.UI
{
    /// <summary>
    /// 전투 효과를 월드에 그린다(웹게임 FieldCombat.renderGround·renderWorld): 바닥의 범위 예고와 남은 자리,
    /// 탄·띠·고리·베기 자국, 무기 타격 이펙트, 적 체력 막대, 떠오르는 글자. 효과 목록은 전투가 가지고, 여기서는 읽어서 그리기만 한다.
    /// HD-2D 필드라 땅에 붙는 것(범위 예고·남은 자리·고리·덫)은 바닥에 누워 그리고(<see cref="DrawFlat"/>),
    /// 몸 높이에 뜨는 것(탄·베기 자국·타격·스킬 그림·잔상·체력 막대·글자)은 땅 자리에서 세운 판을 따라 높이만큼 올라간 곳에 세워 그린다(<see cref="DrawStanding"/>).
    /// 그리는 데 쓰는 렌더러는 처음 모자랄 때만 만들고 계속 다시 쓴다(매 프레임 할당하지 않게).
    /// </summary>
    public sealed class CombatEffectsView : MonoBehaviour
    {
        // 바닥 그림(-100)과 인물(0) 사이, 그리고 인물 위.
        private const int GroundOrder = -40;
        // 넓게 깔리는 땅(불바다, 검게 물든 자리)은 그 위에 선 불길보다 먼저 그린다. 같은 순서면 가운데보다 먼 불길을 덮는다.
        private const int FloorOrder = GroundOrder - 1;
        private const int OverOrder = 60;
        private const int TextOrder = 70;
        // 인물 뒤에 그리는 것(날개, 잔상, 차원의 문). 불길은 그보다 더 뒤의 바닥에 그린다.
        private const int BehindOrder = GroundOrder + 1;
        // 검은 날개가 돋는 어깨 높이.
        private const float WingRootHeight = 1.15f;
        // 날개 그림의 앞쪽 장은 펴지는 모습이고 나머지는 되풀이하는 날갯짓이다(wings-rise.js). 사라질 때는 펴지는 장을 거꾸로 넘겨 접는다.
        private const int WingRiseSteps = 6;
        private const int WingFoldFrames = 4;
        private const int DarkFlames = 20;
        // 검게 물든 자리와 불길이 몸에서 가장자리까지 번지는 프레임.
        private const float DarkSpreadFrames = 16f;
        private const int EllipseSegments = 32;
        private const float GhostAlpha = 0.4f;
        private const int MaxFlames = 84;
        // 몸을 따라다니는 불길은 주인공이 묻히지 않게 가운데를 비우고 성기게 놓는다.
        private const float FollowHollow = 0.55f;
        private const float GoldenAngle = 2.39996f;
        private const float GroundSquash = 0.6f;
        // 불길 하나가 맡는 넓이와 고리에서의 사이(칸), 불바다가 번지는 프레임, 꺼지는 데 걸리는 프레임.
        private const float FlameArea = 0.75f;
        private const float RingFlameSpacing = 0.62f;
        private const float FlameSpreadFrames = 24f;
        private const float FlameDieFrames = 24f;
        // 세로를 누른 고리의 둘레는 같은 반지름의 원보다 이만큼 짧다.
        private const float RingSquash = 0.82f;
        // 화염 낙하가 달군 땅 그림의 반지름(blaze-scorch.js).
        private const float ScorchRadius = 132f / 64f;
        // 내리꽂힌 자세가 보이도록 장판 가운데는 불길을 비운다.
        private const float ScorchHollow = 0.4f;
        // 불씨탄은 손을 떠난 뒤부터 보인다. 그 전에는 꼬리가 던지는 몸을 가린다.
        private const float BoltLeavesHand = 1.5f;
        // 검은 손의 팔 한 토막의 길이와, 손바닥에서 첫 토막 가운데까지의 거리(손 그림의 꼬인 무늬와 이어지는 자리).
        private const float ArmLength = 48f / 64f;
        private const float ArmFromPalm = 96f / 64f;
        // 손목에서 끊긴 손에 팔 한 토막을 잇는 자리.
        private const float ArmFromStub = 54f / 64f;
        // 손이 뻗어 나오는 소용돌이가 뜨는 자리(가슴 앞).
        private const float PalmAhead = 0.95f;
        private static readonly float ThinLine = Pixels(1f);
        // 모래 효과 그림 속 소용돌이의 가로 반지름과 모래 벽의 높이.
        private const float SandSpreadFrames = 16f;
        private const float SandDieFrames = 24f;
        // 물마루의 꼬리 길이.
        private const float SandWaveTail = 2.5f;
        private const float SandWaveRowSpacing = 0.8f;
        // 뱀 그림자: 목에서 주둥이까지의 길이, 마디 수와 간격, 몸이 굽이치는 폭과 한 굽이의 길이.
        private const float SnakeHeadLength = 0.95f;
        private const int SnakeJoints = 30;
        private const float SnakeJointSpacing = 0.14f;
        private const float SnakeSway = 0.4f;
        private const float SnakeSwayLength = 2.3f;
        // 마디 그림은 앞 절반이 굵기 여덟 가지이고 뒤 절반은 같은 굵기의 어두운 무늬다(shadow-body.js).
        private const int SnakeThicknesses = 8;
        private const int SnakeBandJoints = 3;
        // 끝에 다다르면 꼬리부터 땅으로 스며든다.
        private const float SnakeSinkFrom = 0.78f;
        private static readonly float ThickLine = Pixels(2f);
        private static readonly Color TelegraphFill = new Color32(0xff, 0x3a, 0x2a, 0xff);
        private static readonly Color TelegraphEdge = new Color32(0xff, 0x8a, 0x6a, 0xff);
        private static readonly Color BarBack = new Color(8f / 255f, 6f / 255f, 12f / 255f, 0.8f);
        private static readonly Color BarHealthy = new Color32(0xe8, 0x58, 0x4a, 0xff);
        private static readonly Color BarLow = new Color32(0xff, 0x9a, 0x4a, 0xff);
        // 땅에 붙는 효과는 바닥 그림에서 살짝 띄운다(같은 높이면 깜빡인다).
        private static readonly Vector3 GroundLift = Upright.Up * 0.03f;
        // 무늬가 있는 바닥 그림은 풀잎 위로 띄운다(DrawOverGrass). 바닥에 붙이면 풀에 묻혀 무늬가 읽히지 않는다.
        private static readonly Vector3 GrassLift = Upright.Up * 0.14f;
        // 몸 높이 효과는 세운 판에서 카메라 쪽으로 조금 내어, 그 효과가 붙은 몸 그림에 가리지 않게 한다.
        private static readonly Vector3 TowardCamera = Upright.Stand * Vector3.back * 0.25f;
        // 세운 것끼리는 그리는 순서가 아니라 깊이로 가려져서, 인물 뒤에 둘 것은 카메라에서 멀리 민다.
        // 보는 방향으로 밀어야 화면 자리가 그대로라 몸 앞에 그린 층과 어긋나지 않는다.
        private static readonly Vector3 BehindBody = TowardCamera + Quaternion.Euler(FollowCamera.PitchDegrees - 90f, 0f, 0f) * Vector3.forward * 0.36f;
        // 뻗는 손의 자리에는 2D 규칙대로 이만큼(가슴 높이)이 더해져 있다.
        private static readonly float GrabHeight = Pixels(PlayerFighter.ChestPixels);

        [SerializeField] private FieldCombat combat;
        [Tooltip("효과를 빛과 상관없이 그대로 그리는 재질(Sprite-Unlit-Default)")]
        [SerializeField] private Material unlit;
        [Tooltip("잔상을 한 가지 색으로 칠하는 재질(MiniPandoras/Sprite Silhouette)")]
        [SerializeField] private Material silhouette;
        [Tooltip("pixelfx의 빛 층을 더해 그리는 재질(MiniPandoras/Sprite Additive)")]
        [SerializeField] private Material additive;
        [Tooltip("풀잎 위로 띄운 바닥 그림의 재질. 선 인물의 발을 덮지 않는다(MiniPandoras/Sprite On Ground)")]
        [SerializeField] private Material onGround;
        [Tooltip("그 바닥 그림의 빛 층을 더해 그리는 재질")]
        [SerializeField] private Material onGroundLight;
        [SerializeField] private TMP_FontAsset font;
        [Tooltip("무기 타격 이펙트. 오른쪽으로 친 그림이고, 친 방향으로 돌리거나 뒤집어 그린다")]
        [SerializeField] private Sprite[] weaponHitFrames = new Sprite[0];
        [Header("동료를 부를 때의 효과(pixelfx)")]
        [SerializeField] private EffectSheet summonPoof;
        [SerializeField] private EffectSheet demonPoof;
        [SerializeField] private EffectSheet demonClaw;
        [SerializeField] private EffectSheet beastStomp;
        [Tooltip("레벨 업의 빛과 「LEVEL UP!」 글자(pixelfx)")]
        [SerializeField] private EffectSheet levelUp;
        [Header("네오의 홀리나이트(pixelfx)")]
        [SerializeField] private EffectSheet holyShield;
        [SerializeField] private EffectSheet holySmite;
        [SerializeField] private EffectSheet sanctuary;
        [SerializeField] private EffectSheet knightAscend;
        [Header("하스의 광폭화(pixelfx)")]
        [SerializeField] private EffectSheet twinSlash;
        [SerializeField] private EffectSheet tigerDash;
        [SerializeField] private EffectSheet spinRise;
        [SerializeField] private EffectSheet berserkAwaken;
        [Header("모래 판도라(pixelfx)")]
        [SerializeField] private EffectSheet sandGrasp;
        [SerializeField] private EffectSheet sandPillar;
        [SerializeField] private EffectSheet sandWave;
        [SerializeField] private EffectSheet quicksand;
        [SerializeField] private EffectSheet sunSeal;
        [Header("뱀 판도라(pixelfx). Edge는 마디 뒤에 먼저 까는 테두리다")]
        [SerializeField] private EffectSheet snakeStrike;
        [SerializeField] private EffectSheet snakePool;
        [SerializeField] private EffectSheet venomFang;
        [SerializeField] private EffectSheet venomFangBack;
        [SerializeField] private EffectSheet snakeNip;
        [SerializeField] private EffectSheet snakeBody;
        [SerializeField] private EffectSheet snakeBodyEdge;
        [SerializeField] private EffectSheet snakeHead;
        [SerializeField] private EffectSheet snakeHeadFront;
        [SerializeField] private EffectSheet snakeHeadBack;
        [Header("차원 판도라(pixelfx). Back은 몸 뒤에 그리는 층이다")]
        [SerializeField] private EffectSheet phaseShift;
        [SerializeField] private EffectSheet phaseShiftBack;
        [SerializeField] private EffectSheet phaseReturn;
        [SerializeField] private EffectSheet phaseReturnBack;
        [SerializeField] private EffectSheet phaseSlip;
        [SerializeField] private EffectSheet dimensionTearIn;
        [SerializeField] private EffectSheet dimensionTearOut;
        [SerializeField] private EffectSheet dimensionSlit;
        [SerializeField] private EffectSheet dimensionSlitUp;
        [SerializeField] private EffectSheet dimensionSlice;
        [SerializeField] private EffectSheet dimensionCut;
        [SerializeField] private EffectSheet gateEnter;
        [SerializeField] private EffectSheet gateEnterBack;
        [SerializeField] private EffectSheet gateExit;
        [SerializeField] private EffectSheet gateExitBack;
        [Header("악마 판도라(pixelfx). Back은 몸 뒤에 그리는 층이다")]
        [SerializeField] private EffectSheet demonHand;
        [SerializeField] private EffectSheet demonGrip;
        [SerializeField] private EffectSheet demonHandStub;
        [SerializeField] private EffectSheet demonGripStub;
        [SerializeField] private EffectSheet demonArm;
        [SerializeField] private EffectSheet demonPalm;
        [SerializeField] private EffectSheet demonGrasp;
        [SerializeField] private EffectSheet demonSigil;
        [SerializeField] private EffectSheet demonThorns;
        [SerializeField] private EffectSheet demonThornsBack;
        [SerializeField] private EffectSheet demonThorn;
        [SerializeField] private EffectSheet demonThornB;
        [SerializeField] private EffectSheet demonCrack;
        [SerializeField] private EffectSheet demonFlame;
        [SerializeField] private EffectSheet demonFlameLow;
        [SerializeField] private EffectSheet demonGround;
        [SerializeField] private EffectSheet demonAwaken;
        [SerializeField] private EffectSheet demonAwakenBack;
        [SerializeField] private EffectSheet demonWings;
        [Header("불꽃 판도라(pixelfx). Back은 몸 뒤에 그리는 층이다")]
        [SerializeField] private EffectSheet flameBolt;
        [SerializeField] private EffectSheet flameFlare;
        [SerializeField] private EffectSheet flameBurst;
        [SerializeField] private EffectSheet flameKick;
        [SerializeField] private EffectSheet flamePlunge;
        [SerializeField] private EffectSheet flameLand;
        [SerializeField] private EffectSheet flameLandBack;
        [SerializeField] private EffectSheet flameErupt;
        [SerializeField] private EffectSheet flameEruptBack;
        [SerializeField] private EffectSheet flameTongue;
        [SerializeField] private EffectSheet flameTongueLow;
        [SerializeField] private EffectSheet flamePatch;
        [SerializeField] private EffectSheet flameScorch;
        [SerializeField] private EffectSheet flameSeaLeft;
        [SerializeField] private EffectSheet flameSeaRight;

        private readonly List<SpriteRenderer> sprites = new List<SpriteRenderer>();
        private readonly List<LineRenderer> lines = new List<LineRenderer>();
        private readonly List<TextMeshPro> texts = new List<TextMeshPro>();
        private readonly Vector3[] points = new Vector3[EllipseSegments + 1];
        private int spritesUsed;
        private int linesUsed;
        private int textsUsed;
        private Sprite pixel;
        private Sprite disc;

        private void Awake()
        {
            pixel = EffectSprites.Pixel;
            disc = MakeDisc(64);
        }

        private void LateUpdate()
        {
            spritesUsed = 0;
            linesUsed = 0;
            textsUsed = 0;
            CombatEffects effects = combat.Effects;
            DrawTelegraphs(effects.Telegraphs);
            DrawTraps(effects.Traps);
            DrawGhosts(effects.Ghosts);
            DrawZones(effects.Zones);
            DrawWaves(effects.Waves);
            DrawShots(effects.Shots);
            DrawRings(effects.Rings);
            DrawArcs(effects.Arcs);
            DrawImpacts(effects.Impacts);
            DrawGrabs(effects.Grabs);
            DrawSpriteFxs(effects.SpriteFxs);
            DrawHealthBars();
            DrawPopups(effects.Popups);
            HideUnused();
        }

        private void DrawTelegraphs(List<Telegraph> telegraphs)
        {
            foreach (Telegraph t in telegraphs)
            {
                // 차례를 기다리는 예고는 아직 보이지 않는다.
                if (t.Frame < 0)
                {
                    continue;
                }

                // 예고는 시간이 갈수록 안쪽부터 차오른다. 다 차면 그 자리가 터진다.
                float progress = Mathf.Min(1f, t.Frame / (float)t.Duration);
                Vector2 center = t.Center + new Vector2(0f, Pixels(2f));
                if (t.Line != Vector2.zero)
                {
                    DrawChargePath(t, center, progress);
                    continue;
                }

                DrawFlat(disc, center, new Vector2(t.Radius * 2f, t.Radius * 1.2f) * progress, 0f, Faded(TelegraphFill, 0.22f + 0.2f * progress), GroundOrder);
                DrawGroundEllipse(center, t.Radius, t.Radius * 0.6f, 0f, Mathf.PI * 2f, Faded(TelegraphEdge, 0.75f), ThinLine, GroundOrder);
            }
        }

        /// <summary>돌진 길은 몸에서 앞으로 차오른다.</summary>
        private void DrawChargePath(Telegraph t, Vector2 start, float progress)
        {
            float length = t.Line.magnitude;
            float degrees = Mathf.Atan2(t.Line.y, t.Line.x) * Mathf.Rad2Deg;
            Vector2 middle = start + t.Line * 0.5f;
            Vector2 side = new Vector2(-t.Line.y, t.Line.x) / length * t.Radius;
            Color edge = Faded(TelegraphEdge, 0.75f);
            DrawFlat(pixel, start + t.Line * (progress * 0.5f), new Vector2(length * progress, t.Radius * 2f), degrees, Faded(TelegraphFill, 0.22f + 0.2f * progress), GroundOrder);
            DrawFlat(pixel, middle + side, new Vector2(length, ThinLine), degrees, edge, GroundOrder);
            DrawFlat(pixel, middle - side, new Vector2(length, ThinLine), degrees, edge, GroundOrder);
            DrawFlat(pixel, start + t.Line, new Vector2(ThinLine, t.Radius * 2f), degrees, edge, GroundOrder);
        }

        private void DrawZones(List<Zone> zones)
        {
            float spin = Time.time * 60f * 0.15f % (Mathf.PI * 2f);
            foreach (Zone z in zones)
            {
                if (z.Skill.Look == SkillLook.Sand)
                {
                    float left = z.Ticks * z.Interval - z.Timer % z.Interval;
                    float alpha = Mathf.Clamp01(Mathf.Min(z.Timer / SandSpreadFrames, left / SandDieFrames));
                    DrawLayers(quicksand, LoopIndex(quicksand), z.Center, Vector2.one, 0f, FloorOrder, false, alpha);
                    continue;
                }

                if (z.Skill.Look == SkillLook.Demon)
                {
                    DrawBlackWings(z);
                    continue;
                }

                if (z.Skill.Look == SkillLook.Flame)
                {
                    DrawFlames(z);
                    continue;
                }

                IReadOnlyList<Color> palette = z.Skill.Palette;
                Color fill = palette.Count > 3 ? palette[3] : palette[0];
                DrawFlat(disc, z.Center, new Vector2(z.Radius * 2f, z.Radius * 1.2f), 0f, Faded(fill, 0.28f), GroundOrder);
                DrawGroundEllipse(z.Center, z.Radius * 0.8f, z.Radius * 0.48f, spin, spin + 2.2f, Faded(palette[0], 0.6f), ThinLine, GroundOrder);
            }
        }

        /// <summary>
        /// 불타는 자리: 화염 낙하의 장판, 불꽃 고리, 불바다. 땅을 달구고 불길을 채운다. 점 크기를 지키려고 그림은 늘리지 않고 수로 넓이를 맞춘다.
        /// 고리면 둘레를 따라, 아니면 해바라기씨처럼 고르게 놓는다. 불바다는 가운데서 번지고, 끝날 때는 하나씩 꺼진다.
        /// </summary>
        private void DrawFlames(Zone z)
        {
            bool isRing = z.Band > 0f;
            bool isScorch = !isRing && z.Radius <= ScorchRadius;
            float life = Mathf.Clamp01((z.Ticks * z.Interval - z.Timer % z.Interval) / FlameDieFrames);
            float spread = isScorch || isRing ? 1f : Mathf.Clamp01(z.Timer / FlameSpreadFrames);
            if (isScorch)
            {
                DrawLayers(flameScorch, LoopIndex(flameScorch), z.Center, Vector2.one, 0f, FloorOrder, false, life);
            }
            else if (!isRing)
            {
                Sprite left = flameSeaLeft.ColorFrames[LoopIndex(flameSeaLeft)];
                Sprite right = flameSeaRight.ColorFrames[LoopIndex(flameSeaRight)];
                Color tint = Faded(Color.white, Mathf.Min(spread, life));
                DrawOverGrass(left, z.Center, left.bounds.size, 0f, tint, FloorOrder, onGround);
                DrawOverGrass(right, z.Center, right.bounds.size, 0f, tint, FloorOrder, onGround);
            }

            float room = isRing ? Mathf.PI * 2f * z.Radius * RingSquash / RingFlameSpacing : Mathf.PI * z.Radius * z.Radius * GroundSquash / FlameArea;
            int count = Mathf.Clamp(Mathf.CeilToInt(room), 3, MaxFlames);
            for (int i = 0; i < count; i++)
            {
                float spot = isRing ? 1f : Mathf.Lerp(isScorch ? ScorchHollow : 0f, 1f, Mathf.Sqrt((i + 0.5f) / count));
                if (spot > spread || Scatter(i) > life)
                {
                    continue;
                }

                float angle = isRing ? EvenOnRing(i * Mathf.PI * 2f / count) : i * GoldenAngle;
                Vector2 at = z.Center + new Vector2(Mathf.Cos(angle) * z.Radius * spot, Mathf.Sin(angle) * z.Radius * spot * GroundSquash);
                var mirror = new Vector2(i % 2 == 0 ? 1f : -1f, 1f);
                if (isRing && i % 2 == 0)
                {
                    DrawLayers(flamePatch, LoopIndex(flamePatch), at, mirror, 0f, FloorOrder, false);
                }

                EffectSheet flame = i % 5 < 2 ? flameTongue : flameTongueLow;
                int index = (LoopIndex(flame) + i * 3) % flame.FrameCount;
                DrawLayers(flame, index, at, mirror, 0f, GroundOrder, true);
            }
        }

        /// <summary>세로를 누른 고리에서 불길 사이가 고르게 되는 각도. 같은 각도로 나누면 양옆에 몰린다.</summary>
        private static float EvenOnRing(float angle)
        {
            return angle + Mathf.Sin(angle * 2f) * 0.125f;
        }

        /// <summary>번호마다 정해진 0~1의 흩어진 값. 불길이 한 줄로 꺼지지 않게 한다.</summary>
        private static float Scatter(int i)
        {
            return Mathf.Repeat(i * 0.618034f, 1f);
        }

        /// <summary>검게 물든 땅과 그 둘레의 불길, 등에서 펴지는 날개. 점 크기를 지키려고 늘리지 않으므로 자리의 넓이는 그림에 맞춘 값이다.</summary>
        private void DrawBlackWings(Zone z)
        {
            float spread = z.Timer / DarkSpreadFrames;
            if (spread >= 1f)
            {
                DrawLooped(demonGround, z.Center, 1f, false, FloorOrder, false);
            }

            for (int i = 0; i < DarkFlames; i++)
            {
                // 주인공이 묻히지 않게 가운데를 비우고, 큰 불길과 작은 불길을 섞는다.
                float spot = Mathf.Lerp(FollowHollow, 0.96f, Mathf.Sqrt((i + 0.5f) / DarkFlames));
                if (spot > spread)
                {
                    continue;
                }

                float angle = i * GoldenAngle;
                Vector2 at = z.Center + new Vector2(Mathf.Cos(angle) * z.Radius * spot, Mathf.Sin(angle) * z.Radius * spot * GroundSquash);
                EffectSheet flame = i % 5 < 2 ? demonFlame : demonFlameLow;
                int index = (Mathf.FloorToInt(Time.time * flame.FramesPerSecond) + i * 3) % flame.FrameCount;
                DrawLayers(flame, index, at, new Vector2(i % 2 == 0 ? 1f : -1f, 1f), 0f, GroundOrder, true);
            }

            if (z.Follow == null)
            {
                return;
            }

            Sprite wing = demonWings.ColorFrames[WingStep(z)];
            DrawStanding(wing, new Raised(z.Center, WingRootHeight), wing.bounds.size, 0f, Color.white, BehindOrder);
        }

        private int WingStep(Zone z)
        {
            int left = z.Ticks * z.Interval - z.Timer % z.Interval;
            if (left < WingRiseSteps * WingFoldFrames)
            {
                return left / WingFoldFrames;
            }

            int step = Mathf.FloorToInt(z.Timer / 60f * demonWings.FramesPerSecond);
            return step < WingRiseSteps ? step : WingRiseSteps + (step - WingRiseSteps) % (demonWings.FrameCount - WingRiseSteps);
        }

        private void DrawTraps(List<Trap> traps)
        {
            foreach (Trap t in traps)
            {
                // 라의 심판은 땅에 그려지는 해가 예고를 대신한다.
                if (t.Skill.Look == SkillLook.Sand)
                {
                    continue;
                }

                float progress = t.Frame / (float)t.Delay;
                if (t.Skill.Look == SkillLook.Demon)
                {
                    // 번지는 작은 가시는 땅의 금이 예고를 대신한다.
                    if (t.Large)
                    {
                        int index = Mathf.Min(demonSigil.FrameCount - 1, Mathf.FloorToInt(progress * demonSigil.FrameCount));
                        DrawLayers(demonSigil, index, t.Center, Vector2.one, 0f, GroundOrder, false);
                    }

                    continue;
                }

                Vector2 full = new Vector2(t.Radius * 2f, t.Radius * 2f * GroundSquash);
                DrawFlat(disc, t.Center, full * progress, 0f, Faded(t.Skill.MainColor, 0.4f), GroundOrder);
                DrawGroundEllipse(t.Center, t.Radius, t.Radius * GroundSquash, 0f, Mathf.PI * 2f, Faded(t.Skill.AccentColor, 0.85f), ThinLine, GroundOrder);
            }
        }

        /// <summary>가슴 앞의 소용돌이에서 나온 팔과 그 끝의 손. 팔은 손목 쪽부터 이어 붙이고, 남는 틈은 소용돌이가 가린다.</summary>
        private void DrawGrabs(List<Grab> grabs)
        {
            foreach (Grab g in grabs)
            {
                float degrees = Mathf.Atan2(g.Direction.y, g.Direction.x) * Mathf.Rad2Deg;
                // 왼쪽으로 뻗어도 엄지가 아래에 오도록 위아래를 뒤집는다.
                var mirror = new Vector2(1f, g.Direction.x < 0f ? -1f : 1f);
                float room = g.Reach - PalmAhead;
                // 팔이 들어갈 자리가 없을 만큼 가까우면 손목에서 끊긴 손을 그린다. 긴 팔은 소용돌이 뒤로 튀어나온다.
                bool isNear = room < ArmFromPalm;
                float firstLink = isNear ? ArmFromStub : ArmFromPalm;
                int links = isNear ? (room > ArmFromStub ? 1 : 0) : Mathf.RoundToInt((room - ArmFromPalm) / ArmLength + 0.5f);
                for (int k = 0; k < links; k++)
                {
                    DrawLayers(demonArm, LoopIndex(demonArm), AtGrabHeight(g.Tip - g.Direction * (firstLink + k * ArmLength)), mirror, degrees, OverOrder, true);
                }

                EffectSheet hand = g.Holds ? (isNear ? demonGripStub : demonGrip) : (isNear ? demonHandStub : demonHand);
                DrawLayers(hand, LoopIndex(hand), AtGrabHeight(g.Origin + g.Direction * Mathf.Max(g.Reach, PalmAhead)), mirror, degrees, OverOrder, true);
                DrawLayers(demonPalm, LoopIndex(demonPalm), AtGrabHeight(g.Origin + g.Direction * PalmAhead), mirror, degrees, OverOrder, true);
            }
        }

        private void DrawSpriteFxs(List<SpriteFx> list)
        {
            foreach (SpriteFx fx in list)
            {
                DrawPixelFx(fx.Sheet == FxSheet.WeaponTrail ? fx.Trail : PixelFxOf(fx.Sheet), fx);
            }
        }

        /// <summary>pixelfx 효과는 색 층을 보통으로, 빛 층을 더해 겹쳐 그린다.</summary>
        private void DrawPixelFx(EffectSheet sheet, SpriteFx fx)
        {
            int index = Mathf.Min(sheet.FrameCount - 1, fx.Frame * sheet.FrameCount / fx.Duration);
            var mirror = new Vector2(fx.Flipped ? -fx.Scale : fx.Scale, fx.Scale);
            if (fx.Sheet == FxSheet.DemonCrack || fx.Sheet == FxSheet.SnakePool)
            {
                DrawLayers(sheet, index, fx.Position, mirror, 0f, GroundOrder, false);
                return;
            }

            if (fx.Sheet == FxSheet.SunSeal)
            {
                DrawLayers(sheet, index, fx.Position, mirror, 0f, FloorOrder, false);
                DrawLayers(sheet, index, fx.Position, new Vector2(-mirror.x, mirror.y), 0f, FloorOrder, false);
                return;
            }

            EffectSheet back = BackLayerOf(fx.Sheet);
            if (back != null)
            {
                DrawLayers(back, index, fx.Position, mirror, 0f, BehindOrder, true);
            }

            // 공간도약의 출구와 화염 낙하의 불은 통째로 몸 뒤에 둔다. 앞에 두면 미끄러져 서거나 내리꽂히는 자세를 가린다.
            bool isBehind = fx.Sheet == FxSheet.DimensionTearOut || fx.Sheet == FxSheet.FlamePlunge;
            DrawLayers(sheet, index, fx.Position, mirror, 0f, isBehind ? BehindOrder : OverOrder, true);
        }

        /// <summary>몸을 감싸는 효과의 몸 뒤쪽 층. 앞쪽과 장수가 같다. 몸 앞에만 그리는 효과면 null.</summary>
        private EffectSheet BackLayerOf(FxSheet sheet)
        {
            switch (sheet)
            {
                case FxSheet.PhaseShift:
                    return phaseShiftBack;
                case FxSheet.PhaseReturn:
                    return phaseReturnBack;
                case FxSheet.GateEnter:
                    return gateEnterBack;
                case FxSheet.GateExit:
                    return gateExitBack;
                case FxSheet.DemonThorns:
                    return demonThornsBack;
                case FxSheet.DemonAwaken:
                    return demonAwakenBack;
                case FxSheet.FlameLand:
                    return flameLandBack;
                case FxSheet.FlameErupt:
                    return flameEruptBack;
                case FxSheet.VenomFang:
                    return venomFangBack;
                default:
                    return null;
            }
        }

        /// <summary>되풀이하는 pixelfx 효과를 시간에 맞춰 그린다. standing이 아니면 땅에 눕힌다.</summary>
        private void DrawLooped(EffectSheet sheet, Vector2 at, float scale, bool flipped, int order, bool standing)
        {
            DrawLayers(sheet, LoopIndex(sheet), at, new Vector2(flipped ? -scale : scale, scale), 0f, order, standing);
        }

        private static int LoopIndex(EffectSheet sheet)
        {
            return Mathf.FloorToInt(Time.time * sheet.FramesPerSecond) % sheet.FrameCount;
        }

        /// <summary>pixelfx 한 장면: 색 층은 보통으로, 빛 층은 더해서 같은 자리에 겹친다. mirror는 배율이고 음수면 뒤집는다.</summary>
        private void DrawLayers(EffectSheet sheet, int index, Raised at, Vector2 mirror, float degrees, int order, bool standing, float alpha = 1f)
        {
            Sprite color = sheet.ColorFrames[index];
            Sprite light = sheet.LightFrames[index];
            Color tint = Faded(Color.white, alpha);
            if (standing)
            {
                DrawStanding(color, at, Vector2.Scale(color.bounds.size, mirror), degrees, tint, order);
                DrawStanding(light, at, Vector2.Scale(light.bounds.size, mirror), degrees, tint, order, additive);
            }
            else
            {
                DrawOverGrass(color, at.Ground, Vector2.Scale(color.bounds.size, mirror), degrees, tint, order, onGround);
                DrawOverGrass(light, at.Ground, Vector2.Scale(light.bounds.size, mirror), degrees, tint, order, onGroundLight);
            }
        }

        private EffectSheet PixelFxOf(FxSheet sheet)
        {
            switch (sheet)
            {
                case FxSheet.SummonPoof:
                    return summonPoof;
                case FxSheet.DemonPoof:
                    return demonPoof;
                case FxSheet.DemonClaw:
                    return demonClaw;
                case FxSheet.BeastStomp:
                    return beastStomp;
                case FxSheet.LevelUp:
                    return levelUp;
                case FxSheet.HolyShield:
                    return holyShield;
                case FxSheet.HolySmite:
                    return holySmite;
                case FxSheet.Sanctuary:
                    return sanctuary;
                case FxSheet.KnightAscend:
                    return knightAscend;
                case FxSheet.TwinSlash:
                    return twinSlash;
                case FxSheet.TigerDash:
                    return tigerDash;
                case FxSheet.SpinRise:
                    return spinRise;
                case FxSheet.BerserkAwaken:
                    return berserkAwaken;
                case FxSheet.SandGrasp:
                    return sandGrasp;
                case FxSheet.SandPillar:
                    return sandPillar;
                case FxSheet.SunSeal:
                    return sunSeal;
                case FxSheet.PhaseShift:
                    return phaseShift;
                case FxSheet.PhaseReturn:
                    return phaseReturn;
                case FxSheet.PhaseSlip:
                    return phaseSlip;
                case FxSheet.DimensionTearIn:
                    return dimensionTearIn;
                case FxSheet.DimensionTearOut:
                    return dimensionTearOut;
                case FxSheet.DimensionSlit:
                    return dimensionSlit;
                case FxSheet.DimensionSlitUp:
                    return dimensionSlitUp;
                case FxSheet.DimensionSlice:
                    return dimensionSlice;
                case FxSheet.DimensionCut:
                    return dimensionCut;
                case FxSheet.GateEnter:
                    return gateEnter;
                case FxSheet.GateExit:
                    return gateExit;
                case FxSheet.SnakeStrike:
                    return snakeStrike;
                case FxSheet.SnakePool:
                    return snakePool;
                case FxSheet.VenomFang:
                    return venomFang;
                case FxSheet.SnakeNip:
                    return snakeNip;
                case FxSheet.DemonThorns:
                    return demonThorns;
                case FxSheet.DemonThorn:
                    return demonThorn;
                case FxSheet.DemonThornB:
                    return demonThornB;
                case FxSheet.DemonCrack:
                    return demonCrack;
                case FxSheet.DemonGrasp:
                    return demonGrasp;
                case FxSheet.DemonAwaken:
                    return demonAwaken;
                case FxSheet.FlameFlare:
                    return flameFlare;
                case FxSheet.FlameBurst:
                    return flameBurst;
                case FxSheet.FlameKick:
                    return flameKick;
                case FxSheet.FlamePlunge:
                    return flamePlunge;
                case FxSheet.FlameLand:
                    return flameLand;
                case FxSheet.FlameErupt:
                    return flameErupt;
                default:
                    throw new System.ArgumentOutOfRangeException(nameof(sheet), sheet, "그리는 법이 없는 효과다");
            }
        }

        private void DrawGhosts(List<Ghost> ghosts)
        {
            foreach (Ghost g in ghosts)
            {
                float fade = 1f - g.Frame / (float)Ghost.Duration;
                Vector2 size = g.Sprite.bounds.size * CharacterBody.FigureScale;
                DrawStanding(g.Sprite, g.Position, new Vector2(g.Flipped ? -size.x : size.x, size.y), 0f, Faded(g.Tint, GhostAlpha * fade), BehindOrder, silhouette);
            }
        }

        private void DrawWaves(List<Wave> waves)
        {
            foreach (Wave w in waves)
            {
                if (w.Skill.Look == SkillLook.Sand)
                {
                    DrawSandWave(w);
                    continue;
                }

                if (w.Skill.Look == SkillLook.Snake)
                {
                    DrawSnakeShadow(w);
                    continue;
                }

                float angle = Mathf.Atan2(w.Direction.y, w.Direction.x) * Mathf.Rad2Deg;
                float alpha = 0.45f * (1f - w.Travelled / w.Length);
                DrawFlat(pixel, w.Front, new Vector2(Pixels(16f), w.Width), angle, Faded(w.Skill.MainColor, alpha), OverOrder);
                DrawFlat(pixel, w.Front, new Vector2(Pixels(5f), w.Width - Pixels(6f)), angle, Faded(w.Skill.AccentColor, alpha), OverOrder);
            }
        }

        /// <summary>물마루 석 줄이 폭을 채운다. 줄마다 물결이 어긋나 한 장으로 보이지 않는다.</summary>
        private void DrawSandWave(Wave w)
        {
            var across = new Vector2(-w.Direction.y, w.Direction.x);
            var mirror = new Vector2(w.Direction.x < 0f ? -1f : 1f, 1f);
            // 물결 꼬리가 미는 사람을 덮지 않게, 앞쪽에서 피어오른 뒤 밀려 나간다.
            Vector2 crest = w.Front + w.Direction * Mathf.Max(0f, SandWaveTail - w.Travelled);
            float alpha = Mathf.Min(Mathf.Clamp01(w.Travelled / SandWaveTail), Mathf.Clamp01((w.Length - w.Travelled) / (w.Length * 0.2f)));
            for (int row = -1; row <= 1; row++)
            {
                int index = (LoopIndex(sandWave) + (row + 1) * 3) % sandWave.FrameCount;
                Vector2 feet = FieldCombat.Up(crest + across * (row * SandWaveRowSpacing), -8f);
                DrawLayers(sandWave, index, feet, mirror, 0f, OverOrder, true, alpha);
            }
        }

        /// <summary>
        /// 땅을 기는 뱀. 머리가 지나간 굽이진 길을 마디들이 그대로 따라간다. 그림을 돌리지 않고 마디를 이어서, 어느 쪽으로 기어도 점이 흐트러지지 않는다.
        /// </summary>
        private void DrawSnakeShadow(Wave w)
        {
            float neck = w.Travelled - SnakeHeadLength;
            if (neck <= 0f)
            {
                return;
            }

            float sink = Mathf.InverseLerp(SnakeSinkFrom, 1f, w.Travelled / w.Length);
            int joints = Mathf.CeilToInt(SnakeJoints * (1f - sink));
            for (int k = 0; k < joints; k++)
            {
                float along = neck - k * SnakeJointSpacing;
                if (along <= 0f)
                {
                    break;
                }

                // 목은 조금 가늘고, 몸통 가운데부터 꼬리로 갈수록 가늘어진다.
                float body = k / (float)joints;
                int thickness = Mathf.RoundToInt((SnakeThicknesses - 1) * Mathf.Min(0.75f + k * 0.08f, Mathf.Clamp01((1f - body) * 1.7f)));
                Vector2 at = OnSnakeTrack(w, along);
                DrawLayers(snakeBodyEdge, thickness, at, Vector2.one, 0f, OverOrder, true);
                DrawLayers(snakeBody, thickness + (k / SnakeBandJoints % 2 == 0 ? 0 : SnakeThicknesses), at, Vector2.one, 0f, OverOrder + 1, true);
            }

            bool isSideways = Mathf.Abs(w.Direction.x) > Mathf.Abs(w.Direction.y) * 0.6f;
            EffectSheet head = isSideways ? snakeHead : w.Direction.y < 0f ? snakeHeadFront : snakeHeadBack;
            DrawLayers(head, LoopIndex(head), OnSnakeTrack(w, neck), new Vector2(isSideways && w.Direction.x < 0f ? -1f : 1f, 1f), 0f, OverOrder + 2, true);
        }

        /// <summary>뱀이 지나는 길에서 나온 곳부터 along만큼 간 땅 자리.</summary>
        private static Vector2 OnSnakeTrack(Wave w, float along)
        {
            var across = new Vector2(-w.Direction.y, w.Direction.x);
            float sway = Mathf.Sin(along / SnakeSwayLength * Mathf.PI * 2f) * SnakeSway * Mathf.Min(1f, along);
            return FieldCombat.Up(w.Origin, -8f) + w.Direction * along + across * sway;
        }

        private void DrawShots(List<Shot> shots)
        {
            foreach (Shot s in shots)
            {
                if (s.Skill.Look == SkillLook.Flame)
                {
                    if (s.Travelled > BoltLeavesHand)
                    {
                        var mirror = new Vector2(1f, s.Velocity.x < 0f ? -1f : 1f);
                        DrawLayers(flameBolt, LoopIndex(flameBolt), new Raised(s.Spot.Ground, SkillShapes.HandHeight), mirror, Mathf.Atan2(s.Velocity.y, s.Velocity.x) * Mathf.Rad2Deg, OverOrder, true);
                    }

                    continue;
                }

                IReadOnlyList<Color> palette = s.Skill.Palette;
                float outer = Mathf.Max(Pixels(2f), s.Radius * 0.4f) * 2f;
                float inner = Mathf.Max(Pixels(1f), s.Radius * 0.2f) * 2f;
                DrawStanding(disc, s.Spot, new Vector2(outer, outer), 0f, Faded(palette[0], 0.9f), OverOrder);
                DrawStanding(disc, s.Spot, new Vector2(inner, inner), 0f, palette.Count > 2 ? palette[2] : Color.white, OverOrder);
            }
        }

        private void DrawRings(List<Ring> rings)
        {
            foreach (Ring r in rings)
            {
                if (r.Frame < 0)
                {
                    continue;
                }

                // 퍼지면서 옅어진다.
                float progress = r.Frame / (float)r.Duration;
                float radius = r.Radius * (0.4f + 0.6f * progress);
                DrawGroundEllipse(r.Center, radius, radius * 0.62f, 0f, Mathf.PI * 2f, Faded(r.Color, 1f - progress), ThickLine, OverOrder);
            }
        }

        private void DrawArcs(List<Arc> arcs)
        {
            foreach (Arc a in arcs)
            {
                float progress = a.Frame / (float)Arc.Duration;
                float angle = Mathf.Atan2(a.Direction.y, a.Direction.x);
                var center = new Raised(a.Center.Ground - a.Direction * Pixels(6f), a.Center.Height);
                float alpha = 1f - progress;
                float outer = a.Size * (0.7f + progress * 0.4f);
                float inner = a.Size * (0.55f + progress * 0.4f);
                DrawStandingEllipse(center, outer, outer, angle - 1.1f, angle + 1.1f, Faded(a.Color, alpha), ThickLine, OverOrder);
                DrawStandingEllipse(center, inner, inner, angle - 0.8f, angle + 0.8f, Faded(Color.white, alpha), ThinLine, OverOrder);
            }
        }

        private void DrawImpacts(List<Impact> impacts)
        {
            foreach (Impact impact in impacts)
            {
                int index = Mathf.Min(weaponHitFrames.Length - 1, impact.Frame * weaponHitFrames.Length / Impact.Duration);
                Sprite sprite = weaponHitFrames[index];
                Vector2 size = sprite.bounds.size * impact.Scale;
                // 왼쪽은 돌리지 않고 뒤집어, 부스러기가 늘 아래로 떨어지게 한다.
                bool left = impact.Direction.x < 0f;
                float degrees = left ? 0f : Mathf.Atan2(impact.Direction.y, impact.Direction.x) * Mathf.Rad2Deg;
                DrawStanding(sprite, impact.Center, new Vector2(left ? -size.x : size.x, size.y), degrees, Color.white, OverOrder);
            }
        }

        /// <summary>싸우고 있거나 막 맞은 적의 머리 위 체력 막대. 보스는 화면 위쪽에 따로 그린다.</summary>
        private void DrawHealthBars()
        {
            EnemyFighter boss = combat.Encounters.Boss;
            float width = Pixels(18f);
            foreach (EnemyFighter e in combat.EnemyAi.Enemies)
            {
                if (!e.IsAlive || e == boss || (!e.Aggro && e.HpShown <= 0) || (e.Hp >= e.MaxHp && e.HpShown <= 0))
                {
                    continue;
                }

                Vector2 left = e.Position + new Vector2(-width / 2f, 0f);
                float height = Pixels(e.Body.ShownHeight + 4f - 1f);
                DrawStanding(pixel, new Raised(left + new Vector2(width / 2f, 0f), height), new Vector2(width + Pixels(2f), Pixels(4f)), 0f, BarBack, OverOrder);
                float ratio = e.Hp / (float)e.MaxHp;
                float filled = Pixels(Mathf.Round(18f * ratio));
                // 채운 막대는 바탕보다 카메라 쪽으로 조금 더 내어 바탕에 가리지 않게 한다.
                DrawStanding(pixel, new Raised(left + new Vector2(filled / 2f, -0.02f), height), new Vector2(filled, Pixels(2f)), 0f, ratio > 0.3f ? BarHealthy : BarLow, OverOrder + 1);
            }
        }

        private void DrawPopups(List<Popup> popups)
        {
            foreach (Popup p in popups)
            {
                // 14px까지 떠오르며, 마지막 12프레임 동안 사라진다.
                float rise = Pixels(Mathf.Min(14f, p.Frame * 0.7f));
                float alpha = Mathf.Min(1f, (Popup.Duration - p.Frame) / 12f);
                TextMeshPro text = NextText();
                if (p.Text != null)
                {
                    text.SetText(p.Text);
                }
                else
                {
                    text.SetText("{0}", p.Number);
                }

                // 웹게임 글자 크기(px)를 월드 높이로: TextMeshPro는 글자 크기 10이 1유닛이다.
                text.fontSize = Pixels(p.Size) * 10f;
                text.color = Faded(p.Color, alpha);
                text.transform.SetPositionAndRotation(new Raised(p.Position.Ground, p.Position.Height + rise).World + TowardCamera, Upright.Stand);
            }
        }

        // ── 렌더러 꺼내 쓰기 ─────────────────────────────────────

        /// <summary>땅에 붙는 효과: 바닥에 누워 그린다. degrees는 땅 위에서 돌린 각도다.</summary>
        private void DrawFlat(Sprite sprite, Vector2 ground, Vector2 size, float degrees, Color color, int order)
        {
            Place(NextSprite(sprite, color, order, unlit), (Vector3)ground + GroundLift + Ground.LiftAt(ground), Quaternion.Euler(0f, 0f, degrees), size);
        }

        /// <summary>풀잎 위로 띄운 바닥 그림. 선 인물의 발은 덮지 않는다.</summary>
        private void DrawOverGrass(Sprite sprite, Vector2 ground, Vector2 size, float degrees, Color color, int order, Material material)
        {
            Place(NextSprite(sprite, color, order, material), (Vector3)ground + GrassLift + Ground.LiftAt(ground), Quaternion.Euler(0f, 0f, degrees), size);
        }

        /// <summary>몸 높이에 뜨는 효과: 땅 자리에서 세운 판을 따라 높이만큼 올라간 곳에 세워 그린다. degrees는 세운 판 안에서 돌린 각도다.</summary>
        private void DrawStanding(Sprite sprite, Raised at, Vector2 size, float degrees, Color color, int order, Material material = null)
        {
            Place(NextSprite(sprite, color, order, material), at.World + (order == BehindOrder ? BehindBody : TowardCamera), Upright.Stand * Quaternion.Euler(0f, 0f, degrees), size);
        }

        private static void Place(SpriteRenderer renderer, Vector3 position, Quaternion rotation, Vector2 size)
        {
            renderer.transform.SetPositionAndRotation(position, rotation);
            Vector2 native = renderer.sprite.bounds.size;
            renderer.transform.localScale = new Vector3(size.x / native.x, size.y / native.y, 1f);
        }

        /// <summary>검은 손의 한 점(2D 규칙대로 가슴 높이가 더해진 자리)을 땅 자리와 그리는 높이로 나눈다.</summary>
        private static Raised AtGrabHeight(Vector2 flat)
        {
            return new Raised(flat - new Vector2(0f, GrabHeight), SkillShapes.HandHeight);
        }

        private SpriteRenderer NextSprite(Sprite sprite, Color color, int order, Material material)
        {
            if (spritesUsed == sprites.Count)
            {
                var renderer = new GameObject("Effect Sprite").AddComponent<SpriteRenderer>();
                renderer.transform.SetParent(transform, false);
                renderer.sharedMaterial = unlit;
                sprites.Add(renderer);
            }

            SpriteRenderer next = sprites[spritesUsed++];
            next.enabled = true;
            next.sharedMaterial = material != null ? material : unlit;
            next.sprite = sprite;
            next.color = color;
            next.sortingOrder = order;
            return next;
        }

        /// <summary>땅에 그린 타원(또는 그 일부)의 테두리. 각도는 라디안이고 북쪽이 +y다.</summary>
        private void DrawGroundEllipse(Vector2 center, float radiusX, float radiusY, float from, float to, Color color, float width, int order)
        {
            Vector3 lift = GroundLift + Ground.LiftAt(center);
            for (int i = 0; i <= EllipseSegments; i++)
            {
                float angle = Mathf.Lerp(from, to, i / (float)EllipseSegments);
                points[i] = new Vector3(center.x + Mathf.Cos(angle) * radiusX, center.y + Mathf.Sin(angle) * radiusY, 0f) + lift;
            }

            DrawLine(color, width, order);
        }

        /// <summary>몸 높이에 세운 타원 일부(휘두른 자국). 각도는 라디안이고 위쪽(높이)이 +y다.</summary>
        private void DrawStandingEllipse(Raised center, float radiusX, float radiusY, float from, float to, Color color, float width, int order)
        {
            for (int i = 0; i <= EllipseSegments; i++)
            {
                float angle = Mathf.Lerp(from, to, i / (float)EllipseSegments);
                var point = new Raised(center.Ground + new Vector2(Mathf.Cos(angle) * radiusX, 0f), center.Height + Mathf.Sin(angle) * radiusY);
                points[i] = point.World + TowardCamera;
            }

            DrawLine(color, width, order);
        }

        /// <summary>points에 채운 꺾은선을 다음 선 렌더러로 그린다.</summary>
        private void DrawLine(Color color, float width, int order)
        {
            if (linesUsed == lines.Count)
            {
                var created = new GameObject("Effect Line").AddComponent<LineRenderer>();
                created.transform.SetParent(transform, false);
                created.sharedMaterial = unlit;
                created.useWorldSpace = true;
                created.numCapVertices = 0;
                lines.Add(created);
            }

            LineRenderer line = lines[linesUsed++];
            line.enabled = true;
            line.positionCount = points.Length;
            line.SetPositions(points);
            line.startWidth = width;
            line.endWidth = width;
            line.startColor = color;
            line.endColor = color;
            line.sortingOrder = order;
        }

        private TextMeshPro NextText()
        {
            if (textsUsed == texts.Count)
            {
                var created = new GameObject("Effect Text").AddComponent<TextMeshPro>();
                created.transform.SetParent(transform, false);
                created.font = font;
                created.fontStyle = FontStyles.Bold;
                created.alignment = TextAlignmentOptions.Bottom;
                created.textWrappingMode = TextWrappingModes.NoWrap;
                created.rectTransform.sizeDelta = new Vector2(8f, 1f);
                created.rectTransform.pivot = new Vector2(0.5f, 0f);
                created.sortingOrder = TextOrder;
                texts.Add(created);
            }

            TextMeshPro text = texts[textsUsed++];
            text.enabled = true;
            return text;
        }

        private void HideUnused()
        {
            for (int i = spritesUsed; i < sprites.Count; i++)
            {
                sprites[i].enabled = false;
            }

            for (int i = linesUsed; i < lines.Count; i++)
            {
                lines[i].enabled = false;
            }

            for (int i = textsUsed; i < texts.Count; i++)
            {
                texts[i].enabled = false;
            }
        }

        private static Color Faded(Color color, float alpha)
        {
            color.a *= Mathf.Clamp01(alpha);
            return color;
        }

        private static Sprite MakeDisc(int size)
        {
            var texture = new Texture2D(size, size) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            float radius = size / 2f;
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float distance = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(radius, radius));
                    texture.SetPixel(x, y, new Color(1f, 1f, 1f, Mathf.Clamp01(radius - distance)));
                }
            }

            texture.Apply();
            return Sprite.Create(texture, new Rect(0f, 0f, size, size), new Vector2(0.5f, 0.5f), size);
        }
    }
}
