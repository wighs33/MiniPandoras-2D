using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>인물이 바라보는 네 방향. 웹게임의 Dir(down·up·left·right)과 같다.</summary>
    public enum Facing
    {
        Down,
        Up,
        Left,
        Right,
    }

    public static class FacingRules
    {
        // 곧장 위아래로 밀 때 손가락이 조금 흔들려도 좌우로 뒤집히지 않게 남겨 두는 폭. 세로축에서 양옆으로 10도쯤이다.
        private const float UprightShare = 0.17f;
        // 다른 축이 보던 쪽보다 이만큼 커져야 돌아선다. 45도 언저리에서 손가락이 흔들려도 두 쪽을 오가지 않는다.
        private const float TurnShare = 1.2f;

        /// <summary>
        /// 조이스틱 방향에서 바라볼 쪽을 고른다: 더 많이 기운 쪽이다. 공격이 나가는 쪽과 말을 거는 쪽이 된다.
        /// 웹게임은 보던 쪽이 입력에 조금이라도 남아 있으면 그대로 두는데, 키보드와 달리 조이스틱은 정확히 가로나 세로가 되지 않아
        /// 왼쪽으로 가면서 위를 치게 된다. 그래서 절반쯤 기운 대각선에서만 보던 쪽을 지킨다(사용자 요청 2026-12-28).
        /// </summary>
        public static Facing Choose(Facing current, Vector2 input)
        {
            Vector2 held = Step(current);
            float along = Vector2.Dot(input, held);
            float across = Mathf.Abs(input.x * held.y - input.y * held.x);
            return along > 0f && across <= along * TurnShare ? current : From(input);
        }

        /// <summary>세로축에서 왼쪽이나 오른쪽으로 기울었는지. 그림은 가로보다 세로가 큰 대각선에서도 기운 쪽을 본다(사용자 요청 2026-12-28).</summary>
        public static bool LeansSideways(Vector2 direction)
        {
            return Mathf.Abs(direction.x) > direction.magnitude * UprightShare;
        }

        /// <summary>그 방향으로 한 칸(월드, 위쪽이 +y). 웹게임 DIR_VEC를 Unity 좌표로 뒤집은 것이다.</summary>
        public static Vector2 Step(Facing facing)
        {
            switch (facing)
            {
                case Facing.Up:
                    return Vector2.up;
                case Facing.Left:
                    return Vector2.left;
                case Facing.Right:
                    return Vector2.right;
                default:
                    return Vector2.down;
            }
        }

        public static Facing Opposite(Facing facing)
        {
            switch (facing)
            {
                case Facing.Up:
                    return Facing.Down;
                case Facing.Left:
                    return Facing.Right;
                case Facing.Right:
                    return Facing.Left;
                default:
                    return Facing.Up;
            }
        }

        /// <summary>방향 벡터에 가장 가까운 네 방향(웹게임 dirFrom). 가로·세로가 같으면 가로를 고른다.</summary>
        public static Facing From(Vector2 direction)
        {
            if (Mathf.Abs(direction.x) >= Mathf.Abs(direction.y))
            {
                return direction.x >= 0f ? Facing.Right : Facing.Left;
            }

            return direction.y > 0f ? Facing.Up : Facing.Down;
        }
    }
}
