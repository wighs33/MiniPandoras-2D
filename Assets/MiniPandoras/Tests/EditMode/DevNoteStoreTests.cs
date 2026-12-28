using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using MiniPandoras.DevMode;
using MiniPandoras.Dialogue;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace MiniPandoras.Tests
{
    /// <summary>개발자 모드의 기록 파일: 다시 읽어도 그대로이고, 임시 대사의 순서가 지켜지며, 깨진 파일을 덮어쓰지 않는다.</summary>
    public sealed class DevNoteStoreTests
    {
        private string folder;

        [SetUp]
        public void MakeFolder()
        {
            folder = Path.Combine(Application.temporaryCachePath, "DevNoteStoreTests");
            Clean();
        }

        [TearDown]
        public void Clean()
        {
            if (Directory.Exists(folder))
            {
                Directory.Delete(folder, true);
            }
        }

        [Test]
        public void NotesSurviveReading()
        {
            var moment = new DevMoment(2, "2장", "hillia", "시작의 숲", new Vector2Int(17, 33), "cutscene");
            moment.SetLine(new LineSource("chapter2.play.1#1", "{name아, }"), "rang", true, "");
            var note = new DevNote(DevNoteKind.Edit, moment);
            note.WriteLine("rang", LineStyle.Shout, "첫 줄\n둘째 줄");
            new DevNoteStore(folder).Add(note, new byte[] { 1, 2, 3 });

            DevNote read = new DevNoteStore(folder).Notes.Single();

            Assert.That(read.Id, Is.EqualTo(1));
            Assert.That(read.Kind, Is.EqualTo(DevNoteKind.Edit));
            Assert.That(read.Style, Is.EqualTo(LineStyle.Shout));
            Assert.That(read.Text, Is.EqualTo("첫 줄\n둘째 줄"));
            Assert.That(read.IsDone, Is.False);
            Assert.That(read.Moment.Cell, Is.EqualTo(new Vector2Int(17, 33)));
            Assert.That(read.Moment.LineId, Is.EqualTo("chapter2.play.1#1"));
            Assert.That(File.Exists(Path.Combine(folder, read.Shot)), Is.True, "화면 사진이 함께 남는다");
        }

        [Test]
        public void ANoteCanGoRightBeforeOrAfterAnother()
        {
            var store = new DevNoteStore(folder);
            DevNote first = Add(store, "하나");
            Add(store, "둘");
            Add(store, "하나 뒤", first);
            Add(store, "하나 앞", first, true);

            Assert.That(new DevNoteStore(folder).Notes.Select(note => note.Text), Is.EqualTo(new[] { "하나 앞", "하나", "하나 뒤", "둘" }));
        }

        [Test]
        public void ChangesMadeOutsideTheGameAreKept()
        {
            var store = new DevNoteStore(folder);
            Add(store, "하나");
            string path = Path.Combine(folder, "notes.json");
            File.WriteAllText(path, File.ReadAllText(path).Replace("\"status\": \"open\"", "\"status\": \"done\"").Replace("\"result\": \"\"", "\"result\": \"대본에 넣음\""));

            Add(store, "둘");

            Assert.That(store.Notes[0].IsDone, Is.True, "AI가 끝냄으로 바꾼 것을 게임이 덮어쓰지 않는다");
            Assert.That(store.Notes[0].Result, Is.EqualTo("대본에 넣음"));
        }

        [Test]
        public void ABrokenFileIsKeptAside()
        {
            Directory.CreateDirectory(Path.Combine(folder, "shots"));
            File.WriteAllText(Path.Combine(folder, "notes.json"), "{ \"notes\": [ 깨짐");
            File.WriteAllBytes(Path.Combine(folder, "shots", "001.jpg"), new byte[] { 1 });
            // 열 때와 더하기 전에 한 번씩 읽는다. 원본은 저장할 때까지 그 자리에 둔다(AI가 쓰는 도중이었으면 다음에 읽힌다).
            LogAssert.Expect(LogType.Error, new Regex("개발자 기록을 읽지 못해"));
            LogAssert.Expect(LogType.Error, new Regex("개발자 기록을 읽지 못해"));

            var store = new DevNoteStore(folder);
            DevNote added = Add(store, "하나");

            Assert.That(File.ReadAllText(Path.Combine(folder, "notes.broken.json")), Does.Contain("깨짐"));
            Assert.That(added.Id, Is.EqualTo(2), "깨진 기록의 사진 번호는 건너뛴다");
        }

        private static DevNote Add(DevNoteStore store, string text, DevNote beside = null, bool before = false)
        {
            var note = new DevNote(DevNoteKind.After, new DevMoment(1, "1장", "hillia", "시작의 숲", Vector2Int.zero, "cutscene"));
            note.WriteLine("rang", LineStyle.Say, text);
            store.Add(note, null, beside, before);
            return note;
        }
    }
}
