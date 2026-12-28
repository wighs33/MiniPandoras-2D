using System.Collections;
using MiniPandoras.Characters;
using MiniPandoras.Combat;
using MiniPandoras.Player;
using MiniPandoras.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.TestTools;

namespace MiniPandoras.Tests
{
    /// <summary>필드에서 인물이 보이는 모습: 모두 같은 배율과 외곽선이고, 조종하는 인물만 머리 위에 표시가 뜨며, 맵 끝에 서도 흐려지지 않는다.</summary>
    public sealed class FigureLookTests
    {
        private TopDownMover mover;

        [UnitySetUp]
        public IEnumerator LoadField()
        {
            yield return StoryDriver.OpenBareField();
            mover = Object.FindAnyObjectByType<TopDownMover>();
        }

        [UnityTearDown]
        public IEnumerator Close()
        {
            yield return StoryDriver.CloseBareField();
        }

        [UnityTest]
        public IEnumerator EveryoneSharesOneScaleAndOutline()
        {
            var options = new GroupOptions { Id = "look", Enemies = new[] { "brambleWarden" }, At = mover.Character.Cell + new Vector2Int(3, 0), Dummy = true };
            CharacterBody enemy = Object.FindAnyObjectByType<FieldCombat>().EnemyAi.SpawnGroup(options).Enemies[0].Body;
            yield return null;

            SpriteRenderer hero = Picture(mover.Character);
            SpriteRenderer other = Picture(enemy);
            Assert.That(hero.transform.lossyScale.y, Is.EqualTo(CharacterBody.FigureScale).Within(0.001f), "주인공의 배율");
            Assert.That(other.transform.lossyScale.y, Is.EqualTo(CharacterBody.FigureScale).Within(0.001f), "몬스터의 배율");
            Assert.That(hero.sharedMaterial.IsKeywordEnabled("_FIGURE"), Is.True, "외곽선을 두르는 인물 재질이다");
            Assert.That(other.sharedMaterial, Is.SameAs(hero.sharedMaterial), "몬스터도 같은 재질이다");
        }

        [UnityTest]
        public IEnumerator TheMarkerShowsOverTheHeadOnlyWhileThePlayerMovesTheBody()
        {
            PlayerMarker marker = mover.GetComponentInChildren<PlayerMarker>();
            yield return null;
            yield return null;
            Assert.That(marker.IsShown, Is.True, "직접 움직이는 동안 뜬다");
            float head = mover.Character.Sheet.Standing.bounds.max.y;
            Assert.That(marker.transform.localPosition.y, Is.InRange(head, head + 0.2f), "머리 바로 위다");

            mover.Block(this);
            yield return null;
            yield return null;
            Assert.That(marker.IsShown, Is.False, "연출이나 대화로 멈춘 동안은 비켜 준다");

            mover.Unblock(this);
            yield return null;
            yield return null;
            Assert.That(marker.IsShown, Is.True, "조작이 돌아오면 다시 뜬다");
        }

        [UnityTest]
        public IEnumerator TheHeroStaysSharpWhereTheCameraStopsAtTheMapEdge()
        {
            var view = Object.FindAnyObjectByType<FollowCamera>();
            Vector2 start = mover.Character.Position;
            mover.PlaceAt(start + Vector2.up * 200f, Facing.Up);
            view.SnapToTarget();
            // 맵 북쪽 끝에서 멈춘 초점의 조금 위. 초점보다 멀지만 화면 안이다.
            mover.PlaceAt(new Vector2(start.x, view.Focus.y + 6f), Facing.Up);
            view.SnapToTarget();
            yield return null;

            float depth = Vector3.Dot(mover.transform.position - view.transform.position, view.transform.forward);
            Assert.That(depth, Is.GreaterThan(view.Distance + 3f), "카메라가 멈춰 주인공만 멀어졌다");
            // 카메라에는 회상 색(MemoryTint)의 볼륨도 붙어 있어, 화면에 실제로 섞인 값으로 본다.
            var blur = VolumeManager.instance.stack.GetComponent<DepthOfField>();
            Assert.That(blur.gaussianStart.value, Is.GreaterThan(depth), "흐림은 주인공보다 뒤에서 시작한다");
        }

        private static SpriteRenderer Picture(CharacterBody body)
        {
            return body.GetComponentInChildren<CharacterAnimator>().GetComponent<SpriteRenderer>();
        }
    }
}
