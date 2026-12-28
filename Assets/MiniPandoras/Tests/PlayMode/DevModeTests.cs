using System.Collections;
using System.IO;
using System.Linq;
using MiniPandoras.DevMode;
using MiniPandoras.Dialogue;
using MiniPandoras.Input;
using MiniPandoras.UI;
using MiniPandoras.World;
using NUnit.Framework;
using TMPro;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace MiniPandoras.Tests
{
    /// <summary>
    /// 개발자 모드: 메뉴에서 켜고, 2장 첫 대사를 고치고 뒤에 더하면 곧바로 그렇게 나오며, 핀은 시점과 화면 사진을 남긴다.
    /// 직접 걷는 중에 칸에 건 대사는 저장하자마자 한 번, 그 칸에 다시 오면 또 나온다. 끝난(done) 기록은 보이지 않는다.
    /// </summary>
    public sealed class DevModeTests
    {
        private string userFolder;
        private StoryDriver story;
        private DevTools tools;
        private Conversation conversation;

        [UnitySetUp]
        public IEnumerator LoadChapter2()
        {
            TestSaves.Backup();
            // 사용자가 쓴 기록을 건드리지 않게 다른 폴더를 쓴다.
            userFolder = DevNoteStore.Folder;
            DevNoteStore.Folder = Path.Combine(Application.temporaryCachePath, "DevModeTests");
            RemoveNotes();
            story = new StoryDriver { ReadsLines = false };
            yield return story.Open(2);
            tools = Object.FindAnyObjectByType<DevTools>();
            conversation = Object.FindAnyObjectByType<Conversation>();
        }

        [UnityTearDown]
        public IEnumerator Restore()
        {
            StoryDriver.Close();
            RemoveNotes();
            DevNoteStore.Folder = userFolder;
            yield return null;
        }

        [UnityTest]
        public IEnumerator EditedAndAddedLinesShowAtOnce()
        {
            yield return story.Until(() => conversation.IsShowingLine, 30f, "2장 첫 대사");
            string original = conversation.Asked.Text;
            float speed = Time.timeScale;
            yield return TurnOnInTheMenu();

            yield return Press("Safe Area/Tools/Line", "Line Window");
            Assert.That(Time.timeScale, Is.EqualTo(0f), "쓰는 동안 게임이 멈춘다");
            Assert.That(Object.FindAnyObjectByType<PlayerInputReader>().enabled, Is.False, "글을 치는 키가 대사를 넘기지 않는다");
            Assert.That(Field("Line Window").text, Is.EqualTo(original), "고치기는 지금 대사에서 시작한다");
            Write("Line Window", "고친 대사");

            Assert.That(story.Lines.Last(), Is.EqualTo("고친 대사"));
            Assert.That(Time.timeScale, Is.EqualTo(speed));
            Assert.That(Object.FindAnyObjectByType<PlayerInputReader>().enabled, Is.True);

            yield return Press("Safe Area/Tools/Line", "Line Window");
            Click("Line Window/Frame/Tabs/Tab 2");
            Write("Line Window", "뒤에 더한 대사");
            Assert.That(story.Lines.Last(), Is.EqualTo("고친 대사"), "떠 있는 대사는 그대로다");
            conversation.Continue();
            yield return story.Until(() => story.Lines.Last() != "고친 대사", 10f, "다음 대사");
            Assert.That(story.Lines.Last(), Is.EqualTo("뒤에 더한 대사"));

            // AI가 반영하고 끝냄으로 바꾸면 원래 대본대로 나온다.
            string path = Path.Combine(DevNoteStore.Folder, "notes.json");
            File.WriteAllText(path, File.ReadAllText(path).Replace("\"open\"", "\"done\""));
            tools.SetOn(true);
            Assert.That(story.Lines.Last(), Is.EqualTo(original));
        }

        [UnityTest]
        public IEnumerator APinKeepsTheMomentAndAPicture()
        {
            yield return story.Until(() => conversation.IsShowingLine, 30f, "2장 첫 대사");
            tools.SetOn(true);
            yield return Press("Safe Area/Tools/Pin", "Pin Window");
            Write("Pin Window", "여기를 고쳐 주세요");

            DevNote pin = new DevNoteStore(DevNoteStore.Folder).Notes.Single();
            Assert.That(pin.Kind, Is.EqualTo(DevNoteKind.Pin));
            Assert.That(pin.Memo, Is.EqualTo("여기를 고쳐 주세요"));
            Assert.That(pin.Moment.Chapter, Is.EqualTo(2));
            Assert.That(pin.Moment.Map, Is.EqualTo("hillia"));
            Assert.That(pin.Moment.Cell, Is.EqualTo(story.HeroCell));
            Assert.That(pin.Moment.LineId, Is.EqualTo(conversation.Asked.Source.Value.Id));
            Assert.That(new FileInfo(Path.Combine(DevNoteStore.Folder, pin.Shot)).Length, Is.GreaterThan(1000));

            // 목록에서 눌러 지운다.
            yield return Press("Safe Area/Tools/List", "List Window");
            tools.transform.Find("List Window/Frame/Scroll/Content").GetComponentInChildren<DevNoteRow>().GetComponent<Button>().onClick.Invoke();
            Assert.That(Field("Pin Window").text, Is.EqualTo("여기를 고쳐 주세요"));
            Click("Pin Window/Frame/Delete");
            Assert.That(new DevNoteStore(DevNoteStore.Folder).Notes, Is.Empty);
            Click("List Window/Frame/Close");
            Assert.That(Time.timeScale, Is.GreaterThan(0f), "목록을 닫으면 게임이 다시 흐른다");
        }

        [UnityTest]
        public IEnumerator ALineOnACellPlaysNowAndWhenTheHeroComesBack()
        {
            story.ReadsLines = true;
            yield return story.UntilExploring("hillia", "2장 첫 탐험");
            tools.SetOn(true);
            Vector2Int spot = story.HeroCell;

            yield return Press("Safe Area/Tools/Line", "Line Window");
            Write("Line Window", "이 칸의 대사");
            Assert.That(story.Lines.Last(), Is.EqualTo("이 칸의 대사"), "저장하면 바로 한 번 나온다");
            yield return story.Until(() => !story.Mover.IsFrozen, 10f, "조작이 돌아온다");

            int before = story.Lines.Count;
            // 왼쪽 칸에는 방망이가 놓여 있어 주워 버린다.
            story.Mover.PlaceAt(MapCoordinates.CellFoot(spot + Vector2Int.right), Facing.Up);
            yield return null;
            yield return null;
            story.Mover.PlaceAt(MapCoordinates.CellFoot(spot), Facing.Up);
            yield return story.Until(() => story.Lines.Count > before, 10f, "그 칸에 다시 오면 나온다");
            Assert.That(story.Lines.Last(), Is.EqualTo("이 칸의 대사"));
        }

        private IEnumerator TurnOnInTheMenu()
        {
            var menu = Object.FindAnyObjectByType<MenuView>();
            menu.Open();
            var toggle = (RectTransform)tools.transform.Find("Menu Toggle/Safe Area/Toggle");
            yield return Waits.UntilReal(() => toggle.gameObject.activeInHierarchy, "메뉴를 열면 켜기 버튼이 보인다");
            yield return null;
            Assert.That(StoryDriver.PressedAt(toggle), Is.EqualTo(toggle.gameObject));
            toggle.GetComponent<Button>().onClick.Invoke();
            menu.Close();
            Assert.That(tools.IsOn, Is.True);
        }

        /// <summary>도구 버튼이 화면에서 누름을 받는지 보고 누른 뒤, 그 창이 열리기를 기다린다(화면 사진을 찍느라 한 프레임 걸린다).</summary>
        private IEnumerator Press(string button, string window)
        {
            var target = (RectTransform)tools.transform.Find(button);
            // 도구는 메뉴가 다 닫힌 뒤에 나타나고, 한 번 그려져야 누름을 받는다.
            yield return Waits.UntilReal(() => target.gameObject.activeInHierarchy, button);
            yield return null;
            Assert.That(StoryDriver.PressedAt(target), Is.EqualTo(target.gameObject));
            Click(button);
            yield return Waits.UntilReal(() => tools.transform.Find(window).gameObject.activeInHierarchy, window);
        }

        private void Write(string window, string text)
        {
            Field(window).text = text;
            Click(window + "/Frame/Save");
        }

        private TMP_InputField Field(string window)
        {
            return tools.transform.Find(window + "/Frame/Field").GetComponent<TMP_InputField>();
        }

        private void Click(string button)
        {
            tools.transform.Find(button).GetComponent<Button>().onClick.Invoke();
        }

        private static void RemoveNotes()
        {
            if (Directory.Exists(DevNoteStore.Folder))
            {
                Directory.Delete(DevNoteStore.Folder, true);
            }
        }
    }
}
