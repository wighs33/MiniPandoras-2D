using System.Collections;
using System.Collections.Generic;
using MiniPandoras.Dialogue;
using NUnit.Framework;
using UnityEngine;

namespace MiniPandoras.Tests
{
    /// <summary>대화·연출을 건너뛰는 중에도 선택지는 플레이어가 고를 때까지 기다리고, 그동안은 건너뛰기를 멈추라고 알린다. 개발자 모드가 대사를 바꾸는 자리(Rewrite)도 본다.</summary>
    public sealed class ConversationTests
    {
        private GameObject host;
        private Conversation conversation;

        [SetUp]
        public void MakeConversation()
        {
            host = new GameObject("Conversation");
            conversation = host.AddComponent<Conversation>();
        }

        [TearDown]
        public void Clean()
        {
            Object.DestroyImmediate(host);
        }

        [Test]
        public void ChoicesWaitForThePlayerEvenWhileSkipping()
        {
            conversation.Skipping = true;
            int picked = -1;
            IEnumerator choose = conversation.Choose(DialogueLine.Narration("어디로 갈까?"), new[] { "숲", "마을" }, option => picked = option);

            Assert.That(choose.MoveNext(), Is.True);
            Assert.That(conversation.AwaitsPlayer, Is.True, "선택지가 뜨면 플레이어의 답을 기다린다");
            Assert.That(choose.MoveNext(), Is.True, "건너뛰는 중이어도 고르기 전에는 끝나지 않는다");

            conversation.Pick(1);
            Assert.That(choose.MoveNext(), Is.False);
            Assert.That(picked, Is.EqualTo(1));
            Assert.That(conversation.AwaitsPlayer, Is.False);
        }

        [Test]
        public void RewriteShowsTheLinesInOrderInsteadOfTheOriginal()
        {
            conversation.Rewrite = line => new[] { DialogueLine.Narration("앞"), line.WithText("고친 말", line.Style), DialogueLine.Narration("뒤") };
            var shown = new List<string>();
            conversation.LineShown += line => shown.Add(line.Text);
            conversation.Skipping = true;

            Read(conversation.Say(DialogueLine.Narration("원래 말")));

            Assert.That(shown, Is.EqualTo(new[] { "앞", "고친 말", "뒤" }));
            Assert.That(conversation.Asked.Text, Is.EqualTo("원래 말"), "이야기가 낸 대사는 그대로 알 수 있다");
            Assert.That(conversation.IsShowingLine, Is.False);
        }

        [Test]
        public void RefreshShowsOnlyWhatChanged()
        {
            string text = "원래 말";
            conversation.Rewrite = line => new[] { line.WithText(text, line.Style) };
            var shown = new List<string>();
            conversation.LineShown += line => shown.Add(line.Text);
            IEnumerator say = conversation.Say(DialogueLine.Narration("원래 말"));
            say.MoveNext();

            conversation.Refresh();
            Assert.That(shown, Has.Count.EqualTo(1), "달라진 것이 없으면 글자를 다시 찍지 않는다");

            text = "고친 말";
            conversation.Refresh();
            Assert.That(shown, Is.EqualTo(new[] { "원래 말", "고친 말" }));
        }

        [Test]
        public void RefreshKeepsTheChoicesOpen()
        {
            int opened = 0;
            conversation.ChoicesShown += options => opened += 1;
            IEnumerator choose = conversation.Choose(DialogueLine.Narration("어디로 갈까?"), new[] { "숲", "마을" }, option => { });
            choose.MoveNext();

            conversation.Rewrite = line => new[] { line.WithText("어디로 갈래?", line.Style) };
            conversation.Refresh();

            Assert.That(conversation.IsChoosing, Is.True);
            Assert.That(opened, Is.EqualTo(2), "질문을 다시 보이면 선택지도 다시 띄운다");
        }

        // 코루틴 안의 코루틴까지 끝까지 돌린다.
        private static void Read(IEnumerator routine)
        {
            while (routine.MoveNext())
            {
                if (routine.Current is IEnumerator inner)
                {
                    Read(inner);
                }
            }
        }
    }
}
