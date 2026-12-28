using System.Collections.Generic;
using System.Linq;
using MiniPandoras.Characters;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace MiniPandoras.Tests
{
    /// <summary>한 모습으로 들여온 몬스터(Art/DotMonsters)의 시트가 온전하고, 장마다 정해진 시간만큼 머무는지 본다.</summary>
    public sealed class OneLookMonsterTests
    {
        private const string SheetFolder = "Assets/MiniPandoras/Data/Characters/Monsters";
        private const string ArtFolder = "Assets/MiniPandoras/Art/DotMonsters";

        [Test]
        public void EveryMonsterHasItsWholeSetOnOneFootprint()
        {
            string[] folders = AssetDatabase.GetSubFolders(ArtFolder);
            Assert.That(folders, Is.Not.Empty);
            foreach (string folder in folders)
            {
                string id = folder.Substring(ArtFolder.Length + 1);
                CharacterSheet sheet = Load(id);
                Assert.That(sheet.OneLook.Count, Is.EqualTo(9), $"{id}: 서기 1장과 이동 8장");
                Assert.That(sheet.Idle.Count, Is.EqualTo(8), $"{id}: 쉬기 8장");
                Assert.That(sheet.HasTimedWalk, Is.True, id);
                foreach (Sprite picture in sheet.OneLook.Concat(sheet.Idle))
                {
                    Assert.That(picture, Is.Not.Null, id);
                    Assert.That(picture.rect.size, Is.EqualTo(sheet.Standing.rect.size), picture.name);
                    Assert.That(picture.pivot, Is.EqualTo(sheet.Standing.pivot), $"{id}: 발 자리가 다르면 움직일 때 몸이 밀린다");
                }
            }
        }

        [Test]
        public void EachFrameStaysForItsOwnTime()
        {
            // 웅크림 0.102초, 박차기 0.051초 …로 장마다 시간이 다르다.
            CharacterSheet hopper = Load("puddleHopper");
            Assert.That(hopper.WalkStepAt(0f), Is.Zero);
            Assert.That(hopper.WalkStepAt(0.09f), Is.Zero);
            Assert.That(hopper.WalkStepAt(0.12f), Is.EqualTo(1));
            Assert.That(hopper.WalkStepAt(0.17f), Is.EqualTo(2));

            var steps = new List<int>();
            for (float seconds = 0f; steps.Count < 9 && seconds < 2f; seconds += 0.01f)
            {
                int step = hopper.WalkStepAt(seconds);
                if (steps.Count == 0 || steps[steps.Count - 1] != step)
                {
                    steps.Add(step);
                }
            }

            Assert.That(steps, Is.EqualTo(new[] { 0, 1, 2, 3, 4, 5, 6, 7, 0 }), "차례로 넘기고 처음으로 돌아온다");
        }

        private static CharacterSheet Load(string id)
        {
            var sheet = AssetDatabase.LoadAssetAtPath<CharacterSheet>($"{SheetFolder}/{id}.asset");
            Assert.That(sheet, Is.Not.Null, $"{id}의 시트가 없다. MiniPandoras/Import Monsters로 들여온다");
            return sheet;
        }
    }
}
