using System.Collections;
using System.Collections.Generic;
using System.Linq;
using MiniPandoras.Characters;
using MiniPandoras.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;

namespace MiniPandoras.Tests
{
    /// <summary>주인공은 한 모습 그림을 좌우로만 뒤집어 쓴다.</summary>
    public sealed class OneLookTests
    {
        private const float PushSeconds = 0.3f;

        private StoryDriver story;

        private CharacterBody Hero => story.Mover.Character;
        private CharacterAnimator Animator => Hero.GetComponentInChildren<CharacterAnimator>();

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
            StoryDriver.Close();
            yield return null;
        }

        [UnityTest]
        public IEnumerator GoingUpOrDownKeepsTheLastSide()
        {
            yield return Look(Facing.Left, true);
            yield return Look(Facing.Up, true);
            yield return Look(Facing.Down, true);
            yield return Look(Facing.Right, false);
            yield return Look(Facing.Up, false);
            yield return Look(Facing.Down, false);
        }

        [UnityTest]
        public IEnumerator WalkingGoesThroughEveryStepAndStoppingStands()
        {
            // 시험은 네 배속이라(StoryDriver) 초당 60장이면 일곱 프레임이 걸음 한 바퀴와 맞아떨어져 늘 같은 장을 건너뛴다. 한 장에 여러 프레임이 들게 늦춘다.
            Time.timeScale = 0.25f;
            var seen = new HashSet<Sprite>();
            yield return story.Until(() =>
            {
                // 이동이 다음 프레임에 걷기를 다시 정해도, 그리기 전에 다시 정한다.
                Hero.SetWalking(true);
                seen.Add(Animator.Shown);
                return Hero.Sheet.OneLook.Skip(1).All(seen.Contains);
            }, 3f, "걷는 그림을 모두 그린다");

            Hero.SetWalking(false);
            yield return null;
            Assert.That(Animator.Shown, Is.EqualTo(Hero.Sheet.OneLook[0]), "멈추면 서 있는 그림이다");
        }

        [UnityTest]
        public IEnumerator PushingTheStickDiagonallyTurnsTheFigureToThatSide()
        {
            TestInput devices = TestInput.Start();
            try
            {
                yield return Push(devices, new Vector2(0f, 1f));
                yield return Push(devices, new Vector2(-0.4f, 0.9f));
                Assert.That(Animator.IsFlipped, Is.True, "왼쪽 위");
                Assert.That(Hero.Facing, Is.EqualTo(Facing.Up), "위로 더 기울었으니 공격은 위로 나간다");
                yield return Push(devices, new Vector2(-0.9f, 0.4f));
                Assert.That(Hero.Facing, Is.EqualTo(Facing.Left), "왼쪽으로 더 기울면 공격도 왼쪽으로 나간다");

                yield return Push(devices, new Vector2(0.4f, 0.9f));
                Assert.That(Animator.IsFlipped, Is.False, "오른쪽 위");
                yield return Push(devices, new Vector2(-0.4f, -0.9f));
                Assert.That(Animator.IsFlipped, Is.True, "왼쪽 아래");
                yield return Push(devices, new Vector2(0f, -1f));
                Assert.That(Animator.IsFlipped, Is.True, "곧장 아래로 밀면 마지막 쪽을 지킨다");
                yield return Push(devices, new Vector2(0.4f, -0.9f));
                Assert.That(Animator.IsFlipped, Is.False, "오른쪽 아래");
            }
            finally
            {
                devices.Stop();
            }
        }

        [UnityTest]
        public IEnumerator FigureWithFourViewsShowsItsSideOnDiagonals()
        {
            Hero.SetSheet(story.Director.ActorFactory.Sheet("dielChild"));
            Hero.Face(Facing.Up, new Vector2(-0.4f, 0.9f));
            yield return null;
            Assert.That(Animator.IsFlipped, Is.True, "왼쪽 위로 가면 왼쪽을 보는 옆모습");

            Hero.Face(Facing.Up, Vector2.up);
            yield return null;
            Assert.That(Animator.IsFlipped, Is.False, "곧장 위로 가면 뒷모습");
        }

        // 손가락으로 누르고 있는 것처럼 매 프레임 다시 넣는다. 읽은 값이 걸음(FixedUpdate)을 거쳐 그림에 닿을 만큼 누른다.
        private static IEnumerator Push(TestInput devices, Vector2 stick)
        {
            float end = Time.time + PushSeconds;
            while (Time.time < end)
            {
                InputSystem.QueueStateEvent(devices.Pad, new GamepadState { leftStick = stick });
                yield return null;
            }
        }

        private IEnumerator Look(Facing facing, bool flipped)
        {
            Hero.Face(facing);
            yield return null;
            Assert.That(Animator.Shown, Is.EqualTo(Hero.Sheet.OneLook[0]), $"{facing}: 같은 그림");
            Assert.That(Animator.IsFlipped, Is.EqualTo(flipped), $"{facing}: 좌우");
        }
    }
}
