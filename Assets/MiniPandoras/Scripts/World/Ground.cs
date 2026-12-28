using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// 지금 열린 맵의 땅 높이(칸). 걷기·충돌·전투의 규칙은 여전히 XY 평면에서 돌고, 보이는 것만 이 높이만큼 하늘 쪽(<see cref="Upright.Up"/>)으로 든다.
    /// 높이 자료가 없는 맵은 어디나 0이라 예전과 같다. 자료는 맵 프리팹(<see cref="GameMap"/>)이 가지고, 켜질 때 여기에 알린다.
    /// </summary>
    public static class Ground
    {
        // 화면의 한 점이 가리키는 땅을 찾을 때 시선을 따라 내려가는 걸음(칸).
        private const float SightStep = 0.1f;

        private static GameMap map;

        /// <summary>지금 맵에 높낮이가 있는지.</summary>
        public static bool IsUneven => map != null && map.HasHeights;

        /// <summary>그 자리(월드 XY) 땅의 높이.</summary>
        public static float HeightAt(Vector2 position)
        {
            return IsUneven ? map.HeightAt(position) : 0f;
        }

        /// <summary>그 자리에서 땅까지 올리는 옮김.</summary>
        public static Vector3 LiftAt(Vector2 position)
        {
            return Upright.Up * HeightAt(position);
        }

        /// <summary>시선이 처음 닿는 땅의 자리. 앞의 언덕이 뒤의 낮은 땅을 가리므로, 가장 높은 땅에서부터 시선을 따라 내려가며 찾는다.</summary>
        internal static Vector2 Meet(Ray sight, Vector2 onFlat)
        {
            float down = -Vector3.Dot(sight.direction, Upright.Up);
            if (!IsUneven || down < 0.01f)
            {
                return onFlat;
            }

            // 높이가 1 달라질 때 땅 위 자리가 옮겨 가는 만큼
            Vector2 perHeight = -(Vector2)sight.direction / down;
            for (float height = map.TallestGround; height > 0f; height -= SightStep)
            {
                Vector2 at = onFlat + perHeight * height;
                if (map.HeightAt(at) >= height)
                {
                    return at;
                }
            }

            return onFlat;
        }

        internal static void Use(GameMap opened)
        {
            map = opened;
        }

        /// <summary>맵이 꺼질 때. 새 맵이 먼저 켜졌으면 그대로 둔다.</summary>
        internal static void Forget(GameMap closed)
        {
            if (map == closed)
            {
                map = null;
            }
        }
    }
}
