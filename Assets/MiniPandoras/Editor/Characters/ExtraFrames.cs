using System;
using System.Collections.Generic;
using System.IO;
using MiniPandoras.Characters;
using MiniPandoras.Editor.PixelFx;
using MiniPandoras.Editor.WebGame;
using MiniPandoras.World;
using UnityEditor;
using UnityEngine;

namespace MiniPandoras.Editor.Characters
{
    /// <summary>
    /// 웹게임 시트에 덧붙이는 그림 묶음(숨쉬기, 한 모습 걷기, 무기 공격, 스킬 모션)을 그 인물 시트에 넣는다. 폴더에 묶음이름.json과 묶음이름_방향_번호.png가 있고,
    /// 시트의 묶음이름Down·Right·Up 필드로 들어간다. 웹게임 들여오기가 시트를 다시 채운 뒤에 부른다.
    /// 걷기 그림과 같은 배율(논리 1px = 4px)이고 기준점은 발이다.
    /// 숨쉬기는 Tools/WebGame/breathing.py가 웹게임의 서 있는 그림으로 굽는다.
    /// 한 모습 그림(Art/DotCharacters/&lt;id&gt;/walk_번호.png, 첫 장은 서 있는 그림이고 장수는 walk.json의 frames)은 방향이 없고 OneLook에 들어간다. 만든 과정은 Docs/ArtUpgrade/PixelStudy/SOURCES.md.
    /// 자기 날개(같은 폴더의 wings_folded_번호.png와 wings_open_번호.png, 있는 인물만)는 한 모습 그림과 장수와 발 자리가 같고 foldedWings·openWings에 들어간다. 떠 있을 때의 날갯짓(wings_flap_번호.png)은 장수가 달라도 되고 flapWings에 들어간다.
    /// 무기 공격(같은 폴더의 attack_무기id.json과 attack_무기id_0~5.png)은 무기 id를 이름으로 moves에 들어간다. 걷기와 배율이 달라 json이 pixelsPerUnit을 적는다.
    /// json의 trail·heavyTrail은 그 무기의 바람 자국(Tools/PixelFx/effects.json의 이름)이고, 비우면 자국이 없다. Import PixelFx를 먼저 돌린다.
    /// 스킬 모션(같은 폴더의 skill_스킬id.json과 skill_스킬id_번호.png)도 스킬 id를 이름으로 moves에 들어간다. json의 holds가 장마다 머무는 프레임, walkFrom이 걸으면 끊기는 첫 프레임이다.
    /// </summary>
    public static class ExtraFrames
    {
        private const string BreathingRoot = "Assets/MiniPandoras/Art/Breathing";
        private const string OneLookRoot = "Assets/MiniPandoras/Art/DotCharacters";
        private const string AttackPrefix = "attack_";
        private const string SkillPrefix = "skill_";

        [MenuItem("MiniPandoras/Import Breathing Frames")]
        public static void ImportBreathing()
        {
            ImportAll(BreathingRoot, "breathe");
        }

        [MenuItem("MiniPandoras/Import One Look Frames")]
        public static void ImportOneLook()
        {
            foreach (string folder in AssetDatabase.GetSubFolders(OneLookRoot))
            {
                SerializedObject sheet = OpenSheet(folder, "walk", out FrameSetData data, out Vector2 feet);
                WebGameImporter.FillFrames(sheet.FindProperty("oneLook"), folder, "walk", data.frames, feet);
                sheet.ApplyModifiedPropertiesWithoutUndo();
                ImportWings(folder, "wings_folded", "foldedWings");
                ImportWings(folder, "wings_open", "openWings");
                ImportWings(folder, "wings_flap", "flapWings");
                ImportMoves(folder, AttackPrefix);
                ImportMoves(folder, SkillPrefix);
            }

            AssetDatabase.SaveAssets();
        }

        private static void ImportWings(string folder, string set, string field)
        {
            if (!File.Exists($"{folder}/{set}.json"))
            {
                return;
            }

            SerializedObject sheet = OpenSheet(folder, set, out FrameSetData data, out Vector2 feet);
            WebGameImporter.FillFrames(sheet.FindProperty(field), folder, set, data.frames, feet);
            sheet.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void ImportMoves(string folder, string prefix)
        {
            foreach (string file in Directory.GetFiles(folder, prefix + "*.json"))
            {
                string set = Path.GetFileNameWithoutExtension(file);
                ImportMove(folder, set, set.Substring(prefix.Length));
            }
        }

        private static void ImportMove(string folder, string set, string name)
        {
            SerializedObject sheet = OpenSheet(folder, set, out FrameSetData data, out Vector2 feet);
            SerializedProperty move = MoveNamed(sheet.FindProperty("moves"), name);
            WebGameImporter.FillFrames(move.FindPropertyRelative("frames"), folder, set, data.frames, feet, data.pixelsPerUnit);
            move.FindPropertyRelative("trail").objectReferenceValue = TrailNamed(data.trail);
            move.FindPropertyRelative("heavyTrail").objectReferenceValue = TrailNamed(data.heavyTrail);
            FillHolds(move.FindPropertyRelative("holds"), data.holds);
            move.FindPropertyRelative("walkFrom").intValue = data.walkFrom;
            sheet.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void FillHolds(SerializedProperty property, int[] holds)
        {
            property.arraySize = holds.Length;
            for (int i = 0; i < holds.Length; i++)
            {
                property.GetArrayElementAtIndex(i).intValue = holds[i];
            }
        }

        private static EffectSheet TrailNamed(string name)
        {
            return string.IsNullOrEmpty(name) ? null : PixelFxImporter.Load(name);
        }

        private static SerializedProperty MoveNamed(SerializedProperty moves, string name)
        {
            for (int i = 0; i < moves.arraySize; i++)
            {
                SerializedProperty move = moves.GetArrayElementAtIndex(i);
                if (move.FindPropertyRelative("name").stringValue == name)
                {
                    return move;
                }
            }

            moves.arraySize += 1;
            SerializedProperty added = moves.GetArrayElementAtIndex(moves.arraySize - 1);
            added.FindPropertyRelative("name").stringValue = name;
            return added;
        }

        private static void ImportAll(string root, string set)
        {
            foreach (string folder in AssetDatabase.GetSubFolders(root))
            {
                Import(folder, set);
            }

            AssetDatabase.SaveAssets();
        }

        private static void Import(string folder, string set)
        {
            SerializedObject sheet = OpenSheet(folder, set, out FrameSetData data, out Vector2 feet);
            WebGameImporter.FillFrames(sheet.FindProperty(set + "Down"), folder, set + "_down", data.frames, feet);
            WebGameImporter.FillFrames(sheet.FindProperty(set + "Right"), folder, set + "_right", data.frames, feet);
            WebGameImporter.FillFrames(sheet.FindProperty(set + "Up"), folder, set + "_up", data.frames, feet);
            sheet.ApplyModifiedPropertiesWithoutUndo();
        }

        private static SerializedObject OpenSheet(string folder, string set, out FrameSetData data, out Vector2 feet)
        {
            data = WebGameImporter.ReadJson<FrameSetData>($"{folder}/{set}.json");
            var sheet = AssetDatabase.LoadAssetAtPath<CharacterSheet>($"{WebGameImporter.SheetFolder}/{data.id}.asset");
            if (sheet == null)
            {
                throw new KeyNotFoundException($"{set} 그림을 넣을 인물 시트 {data.id}가 없다. MiniPandoras/Import Web Game을 먼저 돌린다");
            }

            feet = new Vector2(data.anchorX / data.width, 1f - data.anchorY / data.height);
            return new SerializedObject(sheet);
        }

        [Serializable]
        private sealed class FrameSetData
        {
            public string id;
            public float width;
            public float height;
            public float anchorX;
            public float anchorY;
            public int frames;
            public float pixelsPerUnit;
            public string trail;
            public string heavyTrail;
            public int[] holds = new int[0];
            public int walkFrom;
        }
    }
}
