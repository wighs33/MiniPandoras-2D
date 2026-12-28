using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// 아래로만 뛰어내리는 턱. 턱 앞에 서서 그쪽으로 밀면 정해진 거리만큼 건너 아래 땅에 내려선다(<see cref="Player.TopDownMover"/>).
    /// 막힌 칸을 넘으므로 되돌아 올라올 수는 없다.
    /// </summary>
    [RequireComponent(typeof(Collider2D))]
    public sealed class Ledge : MonoBehaviour
    {
        [SerializeField] private Facing direction;
        [Tooltip("뛰는 쪽으로 잰 내려설 자리(월드 좌표의 x나 y)")]
        [SerializeField] private float landing;

        // 턱 끝에 비스듬히 걸쳐 서서 뛰어도 비워 둔 자리에 내려서게 안쪽으로 당기는 폭(칸)
        private const float SideMargin = 0.2f;

        public Facing Direction => direction;

        /// <summary>그 자리에서 뛰면 내려설 발 위치. 옆으로는 턱의 폭 안에서 그대로다.</summary>
        public Vector2 LandingFrom(Vector2 feet)
        {
            Bounds edge = GetComponent<Collider2D>().bounds;
            bool sideways = direction == Facing.Left || direction == Facing.Right;
            return sideways
                ? new Vector2(landing, Mathf.Clamp(feet.y, edge.min.y + SideMargin, edge.max.y - SideMargin))
                : new Vector2(Mathf.Clamp(feet.x, edge.min.x + SideMargin, edge.max.x - SideMargin), landing);
        }
    }
}
