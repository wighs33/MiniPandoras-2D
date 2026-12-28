using System.Collections.Generic;
using UnityEngine;

namespace MiniPandoras.Characters
{
    /// <summary>그림의 칠해진 자리. 들여올 때 Unity가 그림마다 떠 둔 윤곽(스프라이트의 물리 모양)으로 잰다.</summary>
    internal static class PictureShape
    {
        // 윤곽을 받아 오는 자리. 돌려쓰므로 싸우는 동안 할당하지 않는다.
        private static readonly List<Vector2> outline = new List<Vector2>(256);

        /// <summary>그림의 그 점(기준점이 원점, 뒤집기 전)이 칠해진 자리인지.</summary>
        public static bool Contains(Sprite picture, Vector2 point)
        {
            Bounds bounds = picture.bounds;
            if (point.x < bounds.min.x || point.x > bounds.max.x || point.y < bounds.min.y || point.y > bounds.max.y)
            {
                return false;
            }

            // 점에서 오른쪽으로 그은 선이 윤곽을 홀수 번 넘으면 안쪽이다. 뚫린 구멍도 윤곽 하나라 저절로 빠진다.
            bool inside = false;
            for (int shape = 0; shape < picture.GetPhysicsOutlineCount(); shape++)
            {
                int count = picture.GetPhysicsOutline(shape, outline);
                for (int i = 0, last = count - 1; i < count; last = i++)
                {
                    Vector2 a = outline[i];
                    Vector2 b = outline[last];
                    if (a.y > point.y != b.y > point.y && point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x)
                    {
                        inside = !inside;
                    }
                }
            }

            return inside;
        }
    }
}
