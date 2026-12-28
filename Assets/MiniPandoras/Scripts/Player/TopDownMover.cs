using System.Collections;
using System.Collections.Generic;
using MiniPandoras.Characters;
using MiniPandoras.Combat;
using MiniPandoras.Input;
using MiniPandoras.World;
using UnityEngine;

namespace MiniPandoras.Player
{
    /// <summary>
    /// 조이스틱으로 주인공을 걷게 한다. 기울인 정도와 상관없이 같은 빠르기로 걷는다(웹게임과 같다).
    /// 발밑 상자(BoxCollider2D)가 맵 충돌에 걸리고, 벽을 비스듬히 밀면 물리가 벽을 따라 미끄러뜨린다.
    /// 싸우는 동안은 전투가 정하는 대로 느려지거나(휘두르는 중) 멈추고(맞고 휘청이는 중), 몸을 돌리지 못한다.
    /// 연출이 주인공을 움직이는 동안은 멈춰 두고(Block), 그동안의 걷기 상태는 연출이 정한다.
    /// 턱(<see cref="Ledge"/>) 앞에서 그쪽으로 잠깐 밀면 아래로 뛰어내린다.
    /// </summary>
    [RequireComponent(typeof(Rigidbody2D), typeof(CharacterBody))]
    public sealed class TopDownMover : MonoBehaviour
    {
        [SerializeField] private PlayerInputReader input;
        [SerializeField] private FieldCombat combat;
        [Tooltip("초당 칸 수. 웹게임 PLAYER_SPEED 1.35px/프레임 × 60fps ÷ 16px")]
        [SerializeField] private float tilesPerSecond = 5.0625f;
        [Tooltip("이보다 덜 기울이면 서 있다")]
        [SerializeField, Range(0f, 1f)] private float deadZone = 0.2f;

        // 턱을 스쳐 지나가다 떨어지지 않게, 턱 쪽으로 이만큼(초) 밀어야 뛴다.
        private const float LedgePushSeconds = 0.18f;
        // 턱 쪽과 이만큼(코사인) 가까운 방향으로 밀 때만 센다.
        private const float LedgeAim = 0.7f;
        // 뛰는 빠르기(초당 칸)와, 짧게 뛰어도 걸리는 시간(초), 떠오르는 높이(칸)
        private const float HopTilesPerSecond = 7f;
        private const float ShortestHop = 0.34f;
        private const float HopHeight = 0.7f;

        private readonly HashSet<object> blockers = new HashSet<object>();
        private Rigidbody2D rigidBody;
        private CharacterBody character;
        private Ledge ledge;
        private float ledgePush;

        public CharacterBody Character => character;
        public bool IsFrozen => blockers.Count > 0;

        /// <summary>조이스틱을 기울여 걸으려 하는 중인지. 막혀서 못 나아가는지는 보는 쪽이 위치로 잰다.</summary>
        public bool IsPushing { get; private set; }

        /// <summary>맵을 옮길 때처럼 주인공을 지점에 내려놓는다.</summary>
        public void PlaceAt(Vector2 position, Facing facing)
        {
            character.PlaceAt(position);
            character.Face(facing);
            character.SetWalking(false);
        }

        /// <summary>
        /// 화면이 바뀌거나 연출이 도는 동안 조작을 받지 않는다. 전투도 그동안 멈춘다.
        /// 맵 이동과 이야기처럼 막는 쪽이 여럿이라 저마다 걸고 풀며, 하나라도 걸려 있으면 멈춘다.
        /// </summary>
        public void Block(object owner)
        {
            if (blockers.Add(owner) && blockers.Count == 1)
            {
                ApplyFrozen(true);
            }
        }

        public void Unblock(object owner)
        {
            if (blockers.Remove(owner) && blockers.Count == 0)
            {
                ApplyFrozen(false);
            }
        }

        private void ApplyFrozen(bool frozen)
        {
            IsPushing = false;
            rigidBody.linearVelocity = Vector2.zero;
            character.SetWalking(false);
            combat.SetControl(!frozen);
        }

        private void Awake()
        {
            rigidBody = GetComponent<Rigidbody2D>();
            character = GetComponent<CharacterBody>();
        }

        /// <summary>막는 쪽이 생기거나 없어질 때만 전투에 알리므로, 처음 상태는 여기서 한 번 알린다.</summary>
        private void Start()
        {
            combat.SetControl(!IsFrozen);
        }

        private void FixedUpdate()
        {
            if (IsFrozen)
            {
                return;
            }

            Vector2 stick = input.Move;
            float factor = combat.MoveFactor();
            bool walking = stick.magnitude >= deadZone && factor > 0f;
            IsPushing = walking;
            character.SetWalking(walking);
            if (walking && PushesOffLedge(stick.normalized))
            {
                StartCoroutine(HopDown(ledge));
                return;
            }

            if (!walking)
            {
                rigidBody.linearVelocity = Vector2.zero;
                return;
            }

            if (combat.CanTurn())
            {
                character.Face(FacingRules.Choose(character.Facing, stick), stick);
            }

            rigidBody.linearVelocity = stick.normalized * (tilesPerSecond * factor);
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (other.TryGetComponent(out Ledge reached))
            {
                ledge = reached;
                ledgePush = 0f;
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            if (ledge != null && other.gameObject == ledge.gameObject)
            {
                ledge = null;
            }
        }

        private bool PushesOffLedge(Vector2 aim)
        {
            if (ledge == null || Vector2.Dot(aim, FacingRules.Step(ledge.Direction)) < LedgeAim)
            {
                ledgePush = 0f;
                return false;
            }

            ledgePush += Time.fixedDeltaTime;
            return ledgePush >= LedgePushSeconds;
        }

        /// <summary>막힌 턱을 넘어 아래 땅까지 포물선으로 뛴다. 그동안 땅 높이 대신 뛰는 높이에 띄운다.</summary>
        private IEnumerator HopDown(Ledge from)
        {
            Block(from);
            character.Face(from.Direction);
            Vector2 start = character.Position;
            Vector2 end = from.LandingFrom(start);
            float startHeight = Ground.HeightAt(start);
            float endHeight = Ground.HeightAt(end);
            float seconds = Mathf.Max(ShortestHop, Vector2.Distance(start, end) / HopTilesPerSecond);
            for (float time = 0f; time < seconds; time += Time.deltaTime)
            {
                float share = time / seconds;
                character.PlaceAt(Vector2.Lerp(start, end, share));
                // 처음엔 떠오르고 갈수록 빨리 떨어진다.
                character.Altitude = Mathf.Lerp(startHeight, endHeight, share * share) + HopHeight * 4f * share * (1f - share);
                yield return null;
            }

            character.PlaceAt(end);
            character.Altitude = null;
            ledge = null;
            Unblock(from);
        }
    }
}
