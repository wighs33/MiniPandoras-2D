using System.Collections;
using System.Linq;
using MiniPandoras.Field;
using MiniPandoras.Stages;
using MiniPandoras.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace MiniPandoras.Tests
{
    /// <summary>면마다 받는 빛(FormLight)은 하늘이 정한다: 바깥 맵은 켜고 실내는 끈다. 낮의 등불은 그늘이 짙은 하늘에서만 켜진다. 무대는 그 빛을 쓰지 않는다.</summary>
    public sealed class FormLightTests
    {
        [UnitySetUp]
        public IEnumerator Open()
        {
            yield return StoryDriver.OpenBareField();
        }

        [UnityTearDown]
        public IEnumerator Close()
        {
            yield return StoryDriver.CloseBareField();
        }

        [UnityTest]
        public IEnumerator OutdoorSkiesUseItAndRoomsDoNot()
        {
            var travel = Object.FindAnyObjectByType<MapTravel>();
            Assert.That(FormLight.Enabled, Is.True, "hillia는 바깥이다");

            travel.LoadNow("castleYard", "fromRoad", Facing.Up);
            yield return null;
            Assert.That(FormLight.Enabled, Is.True);
            Assert.That(travel.CurrentMap.Lights, Is.Not.Empty);
            Assert.That(travel.CurrentMap.Lights.All(lamp => lamp.enabled && lamp.intensity > 0f), Is.True, "해질녘에도 화로가 둘레를 밝힌다");

            travel.LoadNow("adventurersGuild", null, Facing.Up);
            yield return null;
            Assert.That(FormLight.Enabled, Is.False, "실내는 예전 빛 그대로다");

            travel.LoadNow("hillia", "landing", Facing.Down);
            yield return null;
            Assert.That(FormLight.Enabled, Is.True);
            Assert.That(travel.CurrentMap.Lights.Any(lamp => lamp.enabled), Is.False, "아침 숲의 낮 등불은 꺼져 있다");
        }

        [UnityTest]
        public IEnumerator StagesTurnItOffWhileTheyStand()
        {
            Object.FindAnyObjectByType<MapTravel>().LoadNow("castleYard", "fromRoad", Facing.Up);
            yield return null;

            var stage = new GameObject("Stage").AddComponent<StageSetting>();
            Assert.That(FormLight.Enabled, Is.False);

            Object.DestroyImmediate(stage.gameObject);
            Assert.That(FormLight.Enabled, Is.True, "무대를 치우면 필드의 빛으로 돌아온다");
        }
    }
}
