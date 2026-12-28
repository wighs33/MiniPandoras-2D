using System;
using System.IO;
using MiniPandoras.Characters;
using MiniPandoras.Editor.WebGame;
using UnityEditor;
using UnityEngine;

namespace MiniPandoras.Editor.Monsters
{
    /// <summary>
    /// 몬스터 그림을 인물 시트로 들여온다. 전투 수치는 적 에셋(Data/Battle/Monsters)이 정본이라 건드리지 않는다.
    /// - 새 그림(Art/DotMonsters/&lt;id&gt;): 한 모습이다. walk_0은 서 있는 그림, walk_1부터는 걷는 그림, idle_번호는 쉬는 그림이고, 장마다 머무는 시간과 발 자리는 sheet.json이 적는다.
    ///   그림과 json은 Docs/ArtUpgrade/PixelStudy/aseprite/monsters/tool/new/to_game.py가 쓴다.
    /// - 새 그림이 아직 없는 몬스터는 생성기가 그린 방향별 시트(Art/PixelGen/Monsters)를 쓴다.
    /// 그림을 다시 그린 뒤에는 이 메뉴를 돌리고, 새 몬스터면 Refresh Scene Lists로 장면 목록에 시트를 넣는다.
    /// </summary>
    public static class MonsterImporter
    {
        private const string FacingRoot = ArtPaths.RedrawnRoot + "/Monsters";
        private const string OneLookRoot = "Assets/MiniPandoras/Art/DotMonsters";
        private const string SheetFolder = WebGameImporter.SheetFolder + "/Monsters";
        // 한 모습 그림을 쓰는 몬스터에게는 없는 그림들. 옛 그림을 가리킨 채 두면 빌드에 딸려 들어간다.
        private static readonly string[] FacingPictures = { "down", "right", "up", "moves" };

        [MenuItem("MiniPandoras/Import Monsters")]
        public static void ImportMenu()
        {
            AssetDatabase.Refresh();
            Import();
            AssetDatabase.SaveAssets();
        }

        public static void Import()
        {
            foreach (string folder in AssetDatabase.GetSubFolders(FacingRoot))
            {
                if (!AssetDatabase.IsValidFolder($"{OneLookRoot}/{Path.GetFileName(folder)}"))
                {
                    WebGameImporter.ImportCharacter(folder, SheetFolder);
                }
            }

            foreach (string folder in AssetDatabase.GetSubFolders(OneLookRoot))
            {
                ImportOneLook(folder);
            }
        }

        private static void ImportOneLook(string folder)
        {
            var data = WebGameImporter.ReadJson<OneLookData>(folder + "/sheet.json");
            var feet = new Vector2(data.anchorX / data.width, 1f - data.anchorY / data.height);
            var sheet = new SerializedObject(AssetFiles.LoadOrCreate<CharacterSheet>($"{SheetFolder}/{data.id}.asset"));
            sheet.FindProperty("id").stringValue = data.id;
            // 칸은 움직임이 다 들어가게 넓다. 전투가 보는 크기는 서 있는 몸이다.
            sheet.FindProperty("size").vector2Value = new Vector2(data.bodyWidth, data.bodyHeight);
            WebGameImporter.FillFrames(sheet.FindProperty("oneLook"), folder, "walk", 1 + data.walkSeconds.Length, feet);
            WebGameImporter.FillFrames(sheet.FindProperty("idle"), folder, "idle", data.idleSeconds.Length, feet);
            Fill(sheet.FindProperty("walkSeconds"), data.walkSeconds);
            Fill(sheet.FindProperty("idleSeconds"), data.idleSeconds);
            sheet.FindProperty("landingStep").intValue = data.landingStep;
            foreach (string pictures in FacingPictures)
            {
                sheet.FindProperty(pictures).arraySize = 0;
            }

            sheet.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void Fill(SerializedProperty array, float[] values)
        {
            array.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++)
            {
                array.GetArrayElementAtIndex(i).floatValue = values[i];
            }
        }

        /// <summary>한 모습 몬스터의 sheet.json. 길이는 논리 px, 시간은 초다.</summary>
        [Serializable]
        private sealed class OneLookData
        {
            public string id;
            public float width;
            public float height;
            public float anchorX;
            public float anchorY;
            public float bodyWidth;
            public float bodyHeight;
            public float[] idleSeconds;
            public float[] walkSeconds;
            public int landingStep;
        }
    }
}
