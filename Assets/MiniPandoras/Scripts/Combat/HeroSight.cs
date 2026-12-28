using System.Collections.Generic;
using MiniPandoras.Characters;
using MiniPandoras.World;
using UnityEngine;

namespace MiniPandoras.Combat
{
    /// <summary>
    /// 싸우는 적이 조종하는 인물을 가리면 그 적만 비치게 한다(사용자 요청 2026-12-26). 웹게임에 없다.
    /// 재는 법은 나무·집(World.KeepInSight)과 같다: 가슴이나 머리 높이에서 몸 가운데의 왼쪽과 오른쪽이 모두 막혔을 때만 가린 것이다.
    /// 적에게는 3D 충돌체가 없으므로 지금 그린 그림의 윤곽으로 잰다.
    /// </summary>
    internal sealed class HeroSight
    {
        // 발에서 잰 높이(칸). 머리는 얼굴 한가운데다.
        private const float ChestHeight = 0.9f * CharacterBody.FigureScale;
        private const float HeadHeight = 1.6f * CharacterBody.FigureScale;
        private const float HalfWidth = 0.15f;
        // 더 가리지 않아도 잠깐 비친 채 있으므로 매 프레임 볼 까닭이 없다.
        private const int FramesBetweenLooks = 3;

        private readonly FieldCombat combat;
        private readonly List<CharacterBody> hiding = new List<CharacterBody>();
        private int framesUntilLook;

        public HeroSight(FieldCombat combat)
        {
            this.combat = combat;
        }

        /// <summary>한 프레임에 한 번 부른다.</summary>
        public void Step()
        {
            if (--framesUntilLook > 0)
            {
                return;
            }

            framesUntilLook = FramesBetweenLooks;
            if (combat.EnemyAi.EnemyList.Count > 0 && combat.Hero.IsVisible)
            {
                LookAt(ChestHeight);
                LookAt(HeadHeight);
            }
        }

        // 왼쪽과 오른쪽을 서로 다른 적이 막아도 가린 것이다.
        private void LookAt(float height)
        {
            Vector2 feet = combat.Hero.Position;
            Vector3 eye = combat.FollowCamera.transform.position;
            Vector3 left = new Raised(feet + Vector2.left * HalfWidth, height).World;
            Vector3 right = new Raised(feet + Vector2.right * HalfWidth, height).World;
            bool leftHidden = false;
            bool rightHidden = false;
            hiding.Clear();
            foreach (EnemyFighter enemy in combat.EnemyAi.EnemyList)
            {
                // 발이 더 위(북쪽)에 있는 적은 주인공 뒤에 선다.
                if (enemy.Body == null || enemy.Position.y >= feet.y)
                {
                    continue;
                }

                bool hidesLeft = enemy.Body.Covers(eye, left);
                bool hidesRight = enemy.Body.Covers(eye, right);
                if (hidesLeft || hidesRight)
                {
                    hiding.Add(enemy.Body);
                }

                leftHidden |= hidesLeft;
                rightHidden |= hidesRight;
            }

            if (leftHidden && rightHidden)
            {
                foreach (CharacterBody body in hiding)
                {
                    body.MakeWay();
                }
            }
        }
    }
}
