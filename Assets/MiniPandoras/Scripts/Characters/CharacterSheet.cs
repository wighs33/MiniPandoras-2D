using System;
using System.Collections.Generic;
using MiniPandoras.World;
using UnityEngine;

namespace MiniPandoras.Characters
{
    /// <summary>
    /// 웹게임 인물 시트 한 장: 방향마다 걷기 그림(사람 3장, 짐승은 2장일 수 있다)과 대화창 도트 얼굴.
    /// 기술 그림(moves)은 이름으로 찾는다. 보스는 기술 이름, 주인공은 들고 있는 무기의 id나 스킬 id가 이름이라 무기마다 공격 모션이, 스킬마다 스킬 모션이 다르다.
    /// 서 있을 때 숨쉬는 그림은 방향마다 세 단계이고, 사람이 아닌 인물에게는 없다.
    /// 몇몇 인물은 주저앉은 그림과 쓰러진 그림이 따로 있다(PixelLab, PosePicturesImporter가 넣는다). 없는 인물은 서 있는 그림을 자르거나 눕힌다.
    /// 왼쪽은 오른쪽 그림을 뒤집어 쓴다. 에디터의 WebGameImporter가 만든다.
    /// 한 모습 그림(OneLook)이 있는 인물은 맵에서 방향별 그림 대신 그것만 쓴다. 제목 화면과 컷인처럼 뒷모습이 필요한 곳은 방향별 그림을 그대로 쓴다.
    /// 몬스터는 한 모습 그림에 쉬는 그림(idle)과 장마다 머무는 시간이 더 있고, 방향별 그림은 없다(MonsterImporter가 넣는다).
    /// </summary>
    [CreateAssetMenu(menuName = "MiniPandoras/Character Sheet")]
    public sealed class CharacterSheet : ScriptableObject
    {
        /// <summary>숨 한 번이 걸리는 시간. 쉬는 그림(0)에서 숨쉬는 그림 1~3을 거쳐 돌아오는 여덟 박자다.</summary>
        public const float BreathCycleSeconds = 8 * SecondsPerBreathBeat;

        private const float SecondsPerBreathBeat = 0.3f;
        private static readonly int[] BreathBeats = { 0, 1, 2, 3, 2, 1, 0, 0 };

        /// <summary>기술 하나를 쓸 때의 그림(보스의 내려찍기, 주인공의 방망이 휘두르기 …). 왼쪽은 뒤집어 쓴다.</summary>
        [Serializable]
        public struct MovePictures
        {
            [SerializeField] private string name;
            [SerializeField] private Sprite[] frames;
            [Tooltip("무기가 지나간 자리의 바람 자국. 무기 공격이 아니거나 자국이 없으면 비운다")]
            [SerializeField] private EffectSheet trail;
            [Tooltip("마지막 연격의 센 자국")]
            [SerializeField] private EffectSheet heavyTrail;
            [Tooltip("스킬 모션의 장마다 머무는 프레임(1/60초). 부르는 쪽이 빠르기를 정하는 기술과 무기 공격은 비운다")]
            [SerializeField] private int[] holds;
            [Tooltip("스킬 모션에서 이 프레임부터는 걸으면 모션을 끊고 걷기 그림으로 돌아간다")]
            [SerializeField] private int walkFrom;

            public string Name => name;
            public Sprite[] Frames => frames;
            public EffectSheet Trail => trail;
            public EffectSheet HeavyTrail => heavyTrail;
            public int WalkFrom => walkFrom;

            /// <summary>장마다 머무는 시간이 정해져 있다(스킬 모션).</summary>
            public bool IsTimed => holds.Length > 0;

            /// <summary>모션 전체의 프레임 수.</summary>
            public int Length
            {
                get
                {
                    int length = 0;
                    foreach (int hold in holds)
                    {
                        length += hold;
                    }

                    return length;
                }
            }

            /// <summary>모션을 시작한 지 frame프레임째의 진행(0~1). 장의 한가운데를 가리켜 소수 오차로 앞 장이 나오지 않게 한다.</summary>
            public float ProgressAt(int frame)
            {
                int picture = 0;
                while (picture < holds.Length - 1 && frame >= holds[picture])
                {
                    frame -= holds[picture];
                    picture++;
                }

                return (picture + 0.5f) / holds.Length;
            }
        }

        [SerializeField] private string id;
        [Tooltip("한 장의 크기(웹게임 논리 px). 전투가 몸통 높이와 맞는 범위를 이것으로 정한다")]
        [SerializeField] private Vector2 size;
        [SerializeField] private Sprite[] down;
        [SerializeField] private Sprite[] right;
        [SerializeField] private Sprite[] up;
        [Tooltip("맵에서 방향마다 따로 그리지 않고 좌우로만 뒤집어 쓰는 그림. 오른쪽을 보며, 첫 장은 서 있는 그림이고 나머지는 걷는 그림이다. 비어 있으면 방향별 그림을 쓴다")]
        [SerializeField] private Sprite[] oneLook = new Sprite[0];
        [Tooltip("한 모습 인물이 가만히 있을 때 차례로 넘기는 그림. 크기와 발 기준점이 한 모습 그림과 같다. 비어 있으면 첫 장으로 가만히 선다")]
        [SerializeField] private Sprite[] idle = new Sprite[0];
        [Tooltip("쉬는 그림이 장마다 머무는 시간(초)")]
        [SerializeField] private float[] idleSeconds = new float[0];
        [Tooltip("한 모습 그림의 걷는 장(첫 장 다음부터)이 저마다 머무는 시간(초). 비어 있으면 걸음 빠르기에 맞춰 고르게 넘긴다")]
        [SerializeField] private float[] walkSeconds = new float[0];
        [Tooltip("깡충 뛰는 몬스터가 다시 땅에 닿는 걷는 장(0부터). 멈춰도 이 장까지는 마저 뛴다. 뛰지 않으면 0")]
        [SerializeField] private int landingStep;
        [Tooltip("자기 날개가 있는 인물의 접은 날개와 편 날개. 한 모습 그림과 장수·순서·발 기준점이 같아 몸 뒤에 겹치기만 하면 된다. 비어 있으면 모두가 함께 쓰는 날개를 쓴다")]
        [SerializeField] private Sprite[] foldedWings = new Sprite[0];
        [SerializeField] private Sprite[] openWings = new Sprite[0];
        [Tooltip("떠 있을 때 차례로 넘기는 날갯짓 한 바퀴. 발 기준점이 몸 그림과 같다. 비어 있으면 편 날개를 그대로 쓴다")]
        [SerializeField] private Sprite[] flapWings = new Sprite[0];
        [Tooltip("서 있을 때 숨쉬는 그림(방향마다 세 단계, 뒤로 갈수록 숨을 들이쉰다). 첫 걷기 그림과 크기·기준점이 같다")]
        [SerializeField] private Sprite[] breatheDown = new Sprite[0];
        [SerializeField] private Sprite[] breatheRight = new Sprite[0];
        [SerializeField] private Sprite[] breatheUp = new Sprite[0];
        [Tooltip("주저앉은 그림. 아래 가운데가 발밑이다. 없으면 서 있는 그림의 아래를 잘라 쓴다")]
        [SerializeField] private Sprite kneelPicture;
        [Tooltip("쓰러진 그림. 아래 가운데가 발밑이다. 없으면 서 있는 그림을 눕힌다")]
        [SerializeField] private Sprite liePicture;
        [SerializeField] private Sprite portrait;
        [SerializeField] private MovePictures[] moves = new MovePictures[0];

        public string Id => id;
        public Vector2 Size => size;
        public Sprite Portrait => portrait;
        public Sprite KneelPicture => kneelPicture;
        public Sprite LiePicture => liePicture;
        public IReadOnlyList<Sprite> OneLook => oneLook;
        public bool HasOneLook => oneLook.Length > 0;
        public IReadOnlyList<Sprite> Idle => idle;
        /// <summary>걷는 장마다 머무는 시간이 정해져 있다(몬스터).</summary>
        public bool HasTimedWalk => walkSeconds.Length > 0;
        public int LandingStep => landingStep;

        /// <summary>앞을 보고 가만히 서 있는 그림. 도감처럼 멈춘 그림 한 장이 필요한 곳에 쓴다.</summary>
        public Sprite Standing => HasOneLook ? oneLook[0] : down[0];
        public IReadOnlyList<Sprite> FoldedWings => foldedWings;
        public IReadOnlyList<Sprite> OpenWings => openWings;
        public IReadOnlyList<Sprite> FlapWings => flapWings;

        /// <summary>자기 날개가 있는 인물이다(한 모습 그림마다 짝이 되는 날개가 한 장씩 있다).</summary>
        public bool HasOwnWings => HasOneLook && foldedWings.Length == oneLook.Length && openWings.Length == oneLook.Length;

        public IReadOnlyList<Sprite> FramesFor(Facing facing)
        {
            return ByFacing(facing, down, right, up);
        }

        /// <summary>그 기술의 그림. 없으면 null이고 걷기 그림 그대로 쓴다.</summary>
        public IReadOnlyList<Sprite> MoveFrames(string move)
        {
            return TryGetMove(move, out MovePictures pictures) ? pictures.Frames : null;
        }

        /// <summary>그 무기를 휘두른 자리에 남는 바람 자국(heavy는 마지막 연격). 없으면 null이다.</summary>
        public EffectSheet MoveTrail(string move, bool heavy)
        {
            return TryGetMove(move, out MovePictures pictures) ? heavy ? pictures.HeavyTrail : pictures.Trail : null;
        }

        /// <summary>그 이름의 기술 그림과 시간을 찾는다.</summary>
        public bool TryGetMove(string move, out MovePictures found)
        {
            foreach (MovePictures pictures in moves)
            {
                if (pictures.Name == move)
                {
                    found = pictures;
                    return true;
                }
            }

            found = default;
            return false;
        }

        /// <summary>서 있을 때 숨쉬는 그림(없는 인물은 빈 목록).</summary>
        public IReadOnlyList<Sprite> BreathFramesFor(Facing facing)
        {
            return ByFacing(facing, breatheDown, breatheRight, breatheUp);
        }

        /// <summary>숨쉬기 시작한 뒤 seconds초에 보일 숨쉬는 그림. 쉬는 박자이거나 숨쉬는 그림이 없으면 null(걷기 첫 그림을 쓴다).</summary>
        public Sprite BreathFrameAt(Facing facing, float seconds)
        {
            int beat = (int)(seconds / SecondsPerBreathBeat) % BreathBeats.Length;
            int stage = BreathBeats[beat];
            IReadOnlyList<Sprite> breath = BreathFramesFor(facing);
            return stage > 0 && stage <= breath.Count ? breath[stage - 1] : null;
        }

        /// <summary>가만히 선 뒤 seconds초에 보일 쉬는 그림. 쉬는 그림이 없으면 null(한 모습 첫 장을 쓴다).</summary>
        public Sprite IdleFrameAt(float seconds)
        {
            return idle.Length > 0 ? idle[StepAt(idleSeconds, seconds)] : null;
        }

        /// <summary>걷기 시작한 뒤 seconds초에 보일 걷는 장(0부터, 한 모습 그림에서는 그다음 장). <see cref="HasTimedWalk"/>일 때만 쓴다.</summary>
        public int WalkStepAt(float seconds)
        {
            return StepAt(walkSeconds, seconds);
        }

        private static int StepAt(float[] lengths, float seconds)
        {
            float cycle = 0f;
            foreach (float length in lengths)
            {
                cycle += length;
            }

            float left = seconds % cycle;
            int step = 0;
            while (step < lengths.Length - 1 && left >= lengths[step])
            {
                left -= lengths[step];
                step++;
            }

            return step;
        }

        private static Sprite[] ByFacing(Facing facing, Sprite[] facingDown, Sprite[] facingRight, Sprite[] facingUp)
        {
            switch (facing)
            {
                case Facing.Up:
                    return facingUp;
                case Facing.Left:
                case Facing.Right:
                    return facingRight;
                default:
                    return facingDown;
            }
        }
    }
}
