using MiniPandoras.World;
using NUnit.Framework;
using UnityEngine;

namespace MiniPandoras.Tests
{
    public sealed class FieldRulesTests
    {
        [Test]
        public void FacesTheSideTheStickLeansToMost()
        {
            Assert.That(FacingRules.Choose(Facing.Up, new Vector2(-0.9f, 0.4f)), Is.EqualTo(Facing.Left), "위로 가다가 왼쪽으로 크게 기울였다");
            Assert.That(FacingRules.Choose(Facing.Left, new Vector2(-0.3f, -0.9f)), Is.EqualTo(Facing.Down));
            Assert.That(FacingRules.Choose(Facing.Down, new Vector2(0.9f, 0.4f)), Is.EqualTo(Facing.Right));
            Assert.That(FacingRules.Choose(Facing.Up, new Vector2(0f, -1f)), Is.EqualTo(Facing.Down));
        }

        [Test]
        public void KeepsFacingOnAnEvenDiagonal()
        {
            foreach (Vector2 stick in new[] { new Vector2(0.7f, 0.7f), new Vector2(0.74f, 0.67f), new Vector2(0.67f, 0.74f) })
            {
                Assert.That(FacingRules.Choose(Facing.Up, stick), Is.EqualTo(Facing.Up), $"{stick}: 위를 보던 중");
                Assert.That(FacingRules.Choose(Facing.Right, stick), Is.EqualTo(Facing.Right), $"{stick}: 오른쪽을 보던 중");
            }
        }

        [Test]
        public void AnyDiagonalLeansToItsSide()
        {
            Assert.That(FacingRules.LeansSideways(new Vector2(-0.3f, 0.9f)), Is.True, "세로가 더 커도 대각선이다");
            Assert.That(FacingRules.LeansSideways(new Vector2(0.06f, -0.2f)), Is.True, "살짝 기울여도 방향만 본다");
            Assert.That(FacingRules.LeansSideways(new Vector2(0.1f, 1f)), Is.False, "곧장 위로 밀 때 손가락이 흔들린 만큼은 넘긴다");
            Assert.That(FacingRules.LeansSideways(Vector2.zero), Is.False);
        }

        [Test]
        public void CellFootMatchesWebGameStandingSpot()
        {
            // 웹게임은 (x, y)칸의 인물을 논리 (x×16+8, y×16+15)px에 세운다. 1칸 = 16px = 1유닛, 아래쪽이 -y.
            // (17, 33)칸이면 논리 (280, 543)px, 곧 (17.5, -33.9375)유닛이다.
            Vector2 foot = MapCoordinates.CellFoot(new Vector2Int(17, 33));

            Assert.That(foot.x, Is.EqualTo(17.5f).Within(1e-5f));
            Assert.That(foot.y, Is.EqualTo(-33.9375f).Within(1e-5f));
        }
    }
}
