using System.Collections;
using System.Collections.Generic;
using System.Linq;
using MiniPandoras.Characters;
using MiniPandoras.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.TestTools;

namespace MiniPandoras.Tests
{
    /// <summary>편 악마 날개는 몸 뒤에서 날갯짓 그림을 차례로 넘기고, 접으면 한 장에 머문다. 자기 날개가 있는 카일과 악마 디엘은 몸 그림과 짝이 맞는 날개를 함께 뒤집어 쓴다.</summary>
    public sealed class WingTests
    {
        private const int FlapFrames = 8;
        private const float OneFlapSeconds = 1f;

        private StoryDriver story;

        private CharacterBody Hero => story.Mover.Character;
        private SpriteRenderer Wings => Hero.GetComponentsInChildren<SpriteRenderer>(true).First(r => r.name == "Wings");

        [UnitySetUp]
        public IEnumerator StandInTheField()
        {
            TestSaves.Backup();
            story = new StoryDriver();
            yield return story.OpenAndWait(2, "hillia", "2장 첫 탐험");
        }

        [UnityTearDown]
        public IEnumerator Restore()
        {
            Hero.SetWings(WingKind.None, 0f);
            StoryDriver.Close();
            yield return null;
        }

        [UnityTest]
        public IEnumerator OpenDemonWingsGoThroughEveryFlapFrame()
        {
            Hero.SetWings(WingKind.Demon, 1f);
            var seen = new HashSet<Sprite>();

            yield return story.Until(() =>
            {
                seen.Add(Wings.sprite);
                return seen.Count == FlapFrames;
            }, OneFlapSeconds * 2f, "날갯짓 여덟 장을 모두 그린다");

            Assert.That(Wings.enabled, Is.True);
        }

        [UnityTest]
        public IEnumerator SideViewAngelWingsStayBehindTheBack()
        {
            Hero.SetWings(WingKind.Angel, 1f);
            Hero.Face(Facing.Left);
            yield return null;
            Assert.That(Wings.flipX, Is.False, "왼쪽을 보면 그림 그대로 오른쪽으로 뻗는다");

            Hero.Face(Facing.Right);
            yield return null;
            Assert.That(Wings.flipX, Is.True, "오른쪽을 보면 뒤집혀 왼쪽으로 뻗는다");
        }

        [UnityTest]
        public IEnumerator KyleWearsHisOwnWingsBehindEveryStep()
        {
            CharacterBody kyle = Object.FindAnyObjectByType<ActorFactory>().Spawn("kyle", "kyle", Hero.transform.parent, Hero.Position, Facing.Left);
            var animator = kyle.GetComponentInChildren<CharacterAnimator>();
            SpriteRenderer own = kyle.GetComponentsInChildren<SpriteRenderer>(true).First(r => r.name == "Wings");
            kyle.SetWings(WingKind.Angel, 0f);
            kyle.SetWalking(true);
            // 네 배속에 초당 60장이면 걸음 한 바퀴와 맞아떨어져 늘 같은 장을 건너뛴다(OneLookTests와 같다). 한 장에 여러 프레임이 들게 늦춘다.
            Time.timeScale = 0.25f;
            var steps = new HashSet<int>();

            yield return story.Until(() =>
            {
                int step = kyle.Sheet.OneLook.ToList().IndexOf(animator.Shown);
                if (step > 0 && own.enabled)
                {
                    Assert.That(own.sprite, Is.EqualTo(kyle.Sheet.FoldedWings[step]), "걸음마다 짝이 되는 접은 날개");
                    steps.Add(step);
                }

                return steps.Count == kyle.Sheet.OneLook.Count - 1;
            }, 3f, "걷는 그림마다 날개가 따라온다");

            kyle.SetWalking(false);
            kyle.SetWings(WingKind.Angel, 1f);
            kyle.Face(Facing.Right);
            yield return null;
            Assert.That(own.sprite, Is.EqualTo(kyle.Sheet.OpenWings[0]), "편 날개");
            Assert.That(own.flipX, Is.EqualTo(animator.IsFlipped), "몸과 함께 뒤집힌다");
            Assert.That(own.transform.localPosition.z, Is.GreaterThan(0f), "몸보다 뒤에 있다");
            Assert.That(own.shadowCastingMode, Is.EqualTo(ShadowCastingMode.Off), "얼굴에 그림자를 드리우지 않는다");
            Object.Destroy(kyle.gameObject);
        }

        [UnityTest]
        public IEnumerator KyleBeatsHisOwnWingsOnlyInTheAir()
        {
            CharacterBody kyle = Object.FindAnyObjectByType<ActorFactory>().Spawn("kyle", "kyle", Hero.transform.parent, Hero.Position, Facing.Left);
            SpriteRenderer own = kyle.GetComponentsInChildren<SpriteRenderer>(true).First(r => r.name == "Wings");
            kyle.SetWings(WingKind.Angel, 1f);
            kyle.OffsetY = -34f;
            var seen = new HashSet<Sprite>();

            yield return story.Until(() =>
            {
                if (own.enabled && own.sprite != null)
                {
                    seen.Add(own.sprite);
                }

                return kyle.Sheet.FlapWings.All(seen.Contains);
            }, 3f, "떠 있으면 날갯짓 그림을 모두 넘긴다");
            Assert.That(kyle.Sheet.FlapWings.Count, Is.EqualTo(5));

            kyle.OffsetY = 0f;
            yield return null;
            Assert.That(own.sprite, Is.EqualTo(kyle.Sheet.OpenWings[0]), "땅에 닿으면 편 채로 멈춘다");
            Object.Destroy(kyle.gameObject);
        }

        [UnityTest]
        public IEnumerator DemonDielWearsHisOwnWings()
        {
            CharacterBody diel = Object.FindAnyObjectByType<ActorFactory>().Spawn("dielDemon", "dielDemon", Hero.transform.parent, Hero.Position, Facing.Left);
            var animator = diel.GetComponentInChildren<CharacterAnimator>();
            SpriteRenderer own = diel.GetComponentsInChildren<SpriteRenderer>(true).First(r => r.name == "Wings");
            diel.SetWings(WingKind.Demon, 1f);
            yield return null;
            Assert.That(own.sprite, Is.EqualTo(diel.Sheet.OpenWings[0]), "함께 쓰는 악마 날개가 아니라 자기 날개다");
            Assert.That(own.flipX, Is.EqualTo(animator.IsFlipped), "몸과 함께 뒤집힌다");

            diel.SetWings(WingKind.Demon, 0f);
            yield return null;
            Assert.That(own.sprite, Is.EqualTo(diel.Sheet.FoldedWings[0]), "접은 날개");
            Object.Destroy(diel.gameObject);
        }

        [UnityTest]
        public IEnumerator FoldedWingsStayOnOnePicture()
        {
            Hero.SetWings(WingKind.Demon, 0f);
            yield return null;
            Sprite folded = Wings.sprite;

            for (float end = Time.time + OneFlapSeconds; Time.time < end; )
            {
                yield return null;
                Assert.That(Wings.sprite, Is.EqualTo(folded), "접은 날개는 넘기지 않는다");
            }
        }
    }
}
