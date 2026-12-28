using System.Collections;
using MiniPandoras.Characters;
using MiniPandoras.Combat;
using MiniPandoras.Player;
using MiniPandoras.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace MiniPandoras.Tests
{
    /// <summary>주인공을 가린 적만 비치고, 비켜서면 되돌아온다.</summary>
    public sealed class HeroSightTests
    {
        private FieldCombat combat;
        private TopDownMover mover;

        [UnitySetUp]
        public IEnumerator LoadField()
        {
            yield return StoryDriver.OpenBareField();
            combat = Object.FindAnyObjectByType<FieldCombat>();
            mover = Object.FindAnyObjectByType<TopDownMover>();
        }

        [UnityTearDown]
        public IEnumerator Close()
        {
            yield return StoryDriver.CloseBareField();
        }

        [UnityTest]
        public IEnumerator OnlyTheEnemyHidingTheHeroTurnsSeeThrough()
        {
            CharacterBody hider = Dummy("hider", 3);
            CharacterBody other = Dummy("other", -4);

            StandBehind(hider, 0.8f);
            // 그림은 한 프레임 늦게 따라오므로, 더 옅어지지 않을 때까지 기다렸다가 견준다.
            yield return Waits.Until(() => hider.CoverAlpha < 0.38f, 2f, "주인공을 가린 적이 비친다");
            yield return null;
            Assert.That(hider.GetComponentInChildren<CharacterAnimator>().GetComponent<SpriteRenderer>().color.a, Is.EqualTo(hider.CoverAlpha).Within(0.01f), "그림");
            Assert.That(other.CoverAlpha, Is.EqualTo(1f), "가리지 않은 적은 그대로다");

            StandBehind(hider, -0.8f);
            yield return Waits.Until(() => hider.CoverAlpha >= 1f, 2f, "주인공이 앞에 서면 되돌아온다");

            StandBehind(hider, 3f);
            yield return new WaitForSeconds(0.5f);
            Assert.That(hider.CoverAlpha, Is.EqualTo(1f), "뒤에 있어도 가리지 않을 만큼 멀면 그대로다");
        }

        [UnityTest]
        public IEnumerator LookingDoesNotAllocate()
        {
            CharacterBody hider = Dummy("hider", 3);
            StandBehind(hider, 0.8f);
            yield return Waits.Until(() => hider.CoverAlpha < 1f, 2f, "재는 동안 실제로 가린다");
            Assert.That(AllocationCounter.CountOnThisThread(() =>
            {
                for (int frame = 0; frame < 60; frame++)
                {
                    combat.HeroSight.Step();
                }
            }), Is.EqualTo(0));
        }

        // 덤비지 않는 허수아비라 세운 자리에 가만히 있는다.
        private CharacterBody Dummy(string id, int cellsAside)
        {
            Vector2Int at = mover.Character.Cell + new Vector2Int(cellsAside, 0);
            return combat.EnemyAi.SpawnGroup(new GroupOptions { Id = id, Enemies = new[] { "brambleWarden" }, At = at, Dummy = true }).Enemies[0].Body;
        }

        private void StandBehind(CharacterBody enemy, float distance)
        {
            mover.PlaceAt(enemy.Position + Vector2.up * distance, Facing.Down);
            Object.FindAnyObjectByType<FollowCamera>().SnapToTarget();
        }
    }
}
