using System;
using System.Collections;
using System.Collections.Generic;
using MiniPandoras.World;
using UnityEngine;

namespace MiniPandoras.Characters
{
    /// <summary>쓰러짐·무릎 꿇기·납작해짐처럼 걷기 그림 대신 몸 전체를 바꿔 그리는 자세.</summary>
    public enum BodyPose
    {
        Stand,
        Lie,
        Squash,
        Kneel,
        LieInBed,
    }

    /// <summary>등에 펼치는 날개(웹게임 Actor.wings).</summary>
    public enum WingKind
    {
        None,
        Demon,
        Angel,
    }

    /// <summary>몸에서 피어오르는 기운 알갱이(웹게임 Actor.aura).</summary>
    public enum AuraKind
    {
        None,
        Dark,
        Gold,
        Light,
        Rage,
    }

    /// <summary>
    /// 맵 위의 인물 하나. 주인공, 연출 인물, 적이 같이 쓴다(웹게임 Actor).
    /// 바라보는 쪽·걷는 중인지·자세·그림 어긋남·투명도·번쩍임을 가지고, 연출용으로 칸 단위 걷기를 한다.
    /// 그림은 CharacterAnimator가 이 상태를 읽어 그린다.
    /// </summary>
    public sealed class CharacterBody : MonoBehaviour
    {
        /// <summary>
        /// 필드에 보이는 인물·몬스터 그림의 배율(사용자 요청 2026-12-28 「살짝만 더 키우고」). 모두 같은 배율이라 서로의 점 크기는 같다.
        /// 발 자리, 충돌, 공격이 닿는 거리는 이 값과 상관없다.
        /// </summary>
        public const float FigureScale = 1.15f;

        [Tooltip("그림·그림자·감정 아이콘을 담은 자식. 떠오르거나 흔들릴 때 이것만 움직여 발 위치(충돌)는 그대로 둔다")]
        [SerializeField] private Transform visual;
        [SerializeField] private CharacterSheet sheet;
        [Tooltip("연출 걸음의 기본 빠르기: 한 칸에 걸리는 프레임 수(60fps). 웹게임 Actor.speed")]
        [SerializeField] private float framesPerTile = 12f;

        // 주인공을 가린 적이 가장 옅을 때 남는 몫. 절반을 남기면 주인공 몸이 안 읽히고, 나무처럼 0.25만 남기면 적이 사라져 보인다.
        private const float CoverFaintest = 0.375f;

        private readonly SeeThrough cover = new SeeThrough(CoverFaintest);
        private Rigidbody2D body;
        private CharacterAnimator picture;
        private Vector2 offsetPixels;
        // 발밑 땅의 높이(칸). 충돌은 평면에서 돌므로 뿌리는 두고 그림만 든다.
        private float standsAt;
        private float flashFrames;
        private Facing facing = Facing.Down;
        private Facing shownFacing = Facing.Down;

        /// <summary>연출 걸음에서 한 칸을 떼기 시작했다(출발 발 위치, 한 칸 프레임 수). 따라오는 동료가 이것을 보고 뒤따른다.</summary>
        public event Action<Vector2, float> StepStarted;

        public CharacterSheet Sheet => sheet;

        /// <summary>규칙이 쓰는 방향. 공격이 나가는 쪽과 말을 거는 쪽을 정한다.</summary>
        public Facing Facing
        {
            get => facing;
            private set
            {
                facing = value;
                ShownFacing = value;
            }
        }

        /// <summary>그림이 보는 쪽. 대각선으로 갈 때는 <see cref="Facing"/>이 위아래여도 기운 쪽(왼쪽·오른쪽)이다.</summary>
        public Facing ShownFacing
        {
            get => shownFacing;
            private set
            {
                shownFacing = value;
                if (value == Facing.Left || value == Facing.Right)
                {
                    FacesLeft = value == Facing.Left;
                }
            }
        }

        /// <summary>마지막으로 본 좌우가 왼쪽인지. 한 모습뿐인 인물은 위아래로 걸을 때 이 쪽을 그대로 본다.</summary>
        public bool FacesLeft { get; private set; }

        public bool IsWalking { get; private set; }
        public BodyPose Pose { get; private set; } = BodyPose.Stand;
        public WingKind Wings { get; private set; }

        /// <summary>날개가 펴진 정도(0~1). 절반을 넘으면 편 날개 그림이다.</summary>
        public float WingSpread { get; private set; }

        public AuraKind Aura { get; set; }

        /// <summary>공중에 둥실 떠 있는지(웹게임 float). 위아래로 천천히 흔들리고, 2장짜리 그림이면 서 있어도 넘긴다.</summary>
        public bool Floating { get; set; }

        /// <summary>발밑에 그림자를 그릴지(웹게임 shadow). 떠 있는 신처럼 땅에 닿지 않는 인물은 끈다.</summary>
        public bool CastsShadow { get; set; } = true;
        public float FramesPerTile => framesPerTile;
        public bool IsVisible => visual.gameObject.activeSelf;

        /// <summary>그림의 투명도(0~1). 맞은 뒤 무적 동안 깜빡이거나, 쓰러진 적이 사라질 때 쓴다.</summary>
        public float Alpha { get; set; } = 1f;

        /// <summary>주인공을 가려서 비치는 정도(1이면 그대로). <see cref="Alpha"/>에 곱해 그리고, 그림자는 그대로 진다.</summary>
        public float CoverAlpha => cover.Alpha;

        /// <summary>그림을 한 가지 색의 실루엣으로 칠할지(웹게임 shade, 얼어붙음 등). null이면 그림 그대로다.</summary>
        public Color? Shade { get; set; }

        /// <summary>지금 쓰는 기술의 그림 이름(시트의 moves). 무기로 칠 때는 그 무기의 id다. 없으면 null이다.</summary>
        public string Move { get; set; }

        /// <summary>기술 그림을 어디까지 넘겼는지(0~1).</summary>
        public float MoveProgress { get; set; }

        /// <summary>하얗게 번쩍이는 중인지. 웹게임처럼 4프레임 가운데 앞 2프레임만 하얗다.</summary>
        public bool IsFlashLit => flashFrames > 0f && Mathf.CeilToInt(flashFrames) % 4 < 2;

        /// <summary>발 위치(월드).</summary>
        public Vector2 Position => body != null ? body.position : (Vector2)transform.position;

        /// <summary>화면에 보이는 키(논리 px). 머리 위에 띄우는 것(체력 막대·글자)이 쓴다. 시트의 크기는 웹게임 몸 크기라 지금 그림보다 커서, 서 있는 그림으로 잰다.</summary>
        public float ShownHeight => sheet.Standing.bounds.max.y * MapCoordinates.LogicalPixelsPerTile * FigureScale;

        /// <summary>발이 서 있는 칸(웹게임 좌표).</summary>
        public Vector2Int Cell => MapCoordinates.TileAt(Position);

        /// <summary>땅 높이 대신 그림을 띄울 높이(칸). 턱에서 뛰어내리는 동안 쓰고, null이면 발밑 땅을 따른다.</summary>
        public float? Altitude { get; set; }

        /// <summary>뛰는 동안 발이 땅에서 떨어진 높이(칸). 그림자를 땅에 남길 때 쓴다.</summary>
        public float HeightOverGround => Altitude.HasValue ? Mathf.Max(0f, Altitude.Value - Ground.HeightAt(transform.position)) : 0f;

        /// <summary>그림을 발 위치에서 좌우로 옮긴 정도(웹게임 offsetX, 논리 px). 맞고 흔들리거나 휘두를 때 쓴다.</summary>
        public float OffsetX
        {
            get => offsetPixels.x;
            set => SetOffset(new Vector2(value, offsetPixels.y));
        }

        /// <summary>그림을 발 위치에서 위아래로 옮긴 정도. 웹게임 offsetY와 같은 논리 px이고 위쪽이 -다. 하늘에서 떨어지기·뛰어오르기에 쓴다.</summary>
        public float OffsetY
        {
            get => offsetPixels.y;
            set => SetOffset(new Vector2(offsetPixels.x, value));
        }

        public void SetSheet(CharacterSheet value)
        {
            sheet = value;
        }

        public void Face(Facing facing)
        {
            Facing = facing;
        }

        /// <summary>그 방향으로 가거나 겨누며 돌아선다. 규칙의 방향은 facing이고, 그림은 heading이 기운 좌우를 본다.</summary>
        public void Face(Facing facing, Vector2 heading)
        {
            Facing = facing;
            if (FacingRules.LeansSideways(heading))
            {
                ShownFacing = heading.x < 0f ? Facing.Left : Facing.Right;
            }
        }

        /// <summary>그 방향에 가장 가까운 쪽으로 돌아선다.</summary>
        public void FaceToward(Vector2 heading)
        {
            Face(FacingRules.From(heading), heading);
        }

        public void SetPose(BodyPose pose)
        {
            Pose = pose;
        }

        public void SetWings(WingKind wings, float spread)
        {
            Wings = wings;
            WingSpread = spread;
        }

        public void SetVisible(bool visible)
        {
            visual.gameObject.SetActive(visible);
        }

        /// <summary>조작하는 주인공처럼 물리로 걷는 인물이 걷는 중인지 알려 준다.</summary>
        public void SetWalking(bool walking)
        {
            IsWalking = walking;
        }

        /// <summary>그 눈에서 그 점을 볼 때 이 몸의 그림이 막는지(월드 자리).</summary>
        public bool Covers(Vector3 eye, Vector3 point)
        {
            return IsVisible && picture.Covers(eye, point);
        }

        /// <summary>지금 주인공을 가리고 있다고 알린다. 부르는 동안 듬성듬성 비치고, 부르지 않으면 되돌아온다.</summary>
        public void MakeWay()
        {
            cover.MakeWay();
        }

        /// <summary>그 프레임 수(60fps)만큼 하얗게 번쩍인다. 더 길게 남은 번쩍임은 줄이지 않는다.</summary>
        public void Flash(float frames)
        {
            flashFrames = Mathf.Max(flashFrames, frames);
        }

        public void PlaceAt(Vector2 position)
        {
            if (body != null)
            {
                body.position = position;
                body.linearVelocity = Vector2.zero;
            }

            transform.position = position;
        }

        public void PlaceAt(Vector2Int cell, Facing facing)
        {
            PlaceAt(MapCoordinates.CellFoot(cell));
            Facing = facing;
        }

        /// <summary>
        /// 풀에서 다시 꺼낸 몸을 처음 만든 몸과 같게 되돌린다(<see cref="ActorFactory"/>).
        /// 그림은 CharacterAnimator가 매 프레임 이 상태에서 다시 고르므로, 상태만 되돌리면 그림도 따라온다.
        /// </summary>
        internal void ResetForReuse()
        {
            StepStarted = null;
            Facing = Facing.Down;
            FacesLeft = false;
            IsWalking = false;
            Pose = BodyPose.Stand;
            SetWings(WingKind.None, 0f);
            Aura = AuraKind.None;
            Floating = false;
            CastsShadow = true;
            Alpha = 1f;
            cover.Clear();
            Shade = null;
            Altitude = null;
            Move = null;
            MoveProgress = 0f;
            flashFrames = 0f;
            SetOffset(Vector2.zero);
            SetVisible(true);
            // 적이 알아챌 때 띄운 「!」가 남아 있으면 다음에 선 인물의 머리 위에 뜬다.
            EmoteBalloon balloon = GetComponentInChildren<EmoteBalloon>(true);
            if (balloon != null)
            {
                balloon.Hide();
            }
        }

        /// <summary>
        /// 정해진 방향을 차례로 한 칸씩 걷는다. 연출 걸음이라 충돌을 무시한다(웹게임과 같다).
        /// </summary>
        public IEnumerator Walk(IReadOnlyList<Facing> steps, float stepFrames, Facing? finalFacing)
        {
            float seconds = stepFrames / 60f;
            foreach (Facing step in steps)
            {
                Facing = step;
                IsWalking = true;
                Vector2 from = Position;
                Vector2 to = from + FacingRules.Step(step);
                StepStarted?.Invoke(from, stepFrames);
                for (float time = 0f; time < seconds; time += Time.deltaTime)
                {
                    PlaceAt(Vector2.Lerp(from, to, time / seconds));
                    yield return null;
                    // 걸음은 다른 컴포넌트가 돌리므로, 걷는 도중 맵이 바뀌어 이 몸이 사라지면 여기서 멈춘다.
                    if (this == null)
                    {
                        yield break;
                    }
                }

                PlaceAt(to);
            }

            IsWalking = false;
            if (finalFacing.HasValue)
            {
                Facing = finalFacing.Value;
            }
        }

        private void Awake()
        {
            body = GetComponent<Rigidbody2D>();
            picture = GetComponentInChildren<CharacterAnimator>(true);
            visual.localScale = Vector3.one * FigureScale;
        }

        private void Update()
        {
            if (flashFrames > 0f)
            {
                flashFrames -= Time.deltaTime * 60f;
            }

            cover.Step();
        }

        // 걷기(물리 보간)와 연출 걸음이 자리를 옮긴 뒤에 그 자리의 땅 높이로 올려 세운다.
        private void LateUpdate()
        {
            float height = Altitude ?? Ground.HeightAt(transform.position);
            if (height != standsAt)
            {
                standsAt = height;
                PlaceVisual();
            }
        }

        private void SetOffset(Vector2 pixels)
        {
            offsetPixels = pixels;
            PlaceVisual();
        }

        private void PlaceVisual()
        {
            // visual은 뒤로 젖혀 세운 부모 밑에 있다. 땅의 높이는 젖히지 않은 진짜 위쪽으로 더한다.
            Vector3 lift = visual.parent.InverseTransformVector(Upright.Up * standsAt);
            visual.localPosition = new Vector3(offsetPixels.x, -offsetPixels.y, 0f) / MapCoordinates.LogicalPixelsPerTile + lift;
        }
    }
}
