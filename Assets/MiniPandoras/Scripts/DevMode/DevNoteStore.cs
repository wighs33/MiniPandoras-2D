using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace MiniPandoras.DevMode
{
    /// <summary>
    /// 개발자 모드의 기록을 폴더 하나에 둔다: notes.json과 화면 사진 shots/번호.jpg.
    /// 에디터에서는 프로젝트의 DevNotes 폴더(git에 올리지 않는다)라서 AI가 바로 읽고, 폰에서는 앱의 저장 폴더라서 adb로 가져온다.
    /// 게임을 켜 둔 동안에도 AI가 파일을 고칠 수 있으므로, 바꾸기 전에 늘 다시 읽는다.
    /// </summary>
    public sealed class DevNoteStore
    {
        [Serializable]
        private sealed class NoteFile
        {
            [SerializeField] private List<DevNote> notes = new List<DevNote>();

            public List<DevNote> Notes => notes;
        }

        private const string FileName = "notes.json";
        private const string BrokenName = "notes.broken.json";
        private const string ShotFolder = "shots";

        private readonly string folder;
        private NoteFile file = new NoteFile();

        public DevNoteStore(string folder)
        {
            this.folder = folder;
            Reload();
        }

        /// <summary>기록을 두는 폴더. 테스트가 사용자의 기록을 건드리지 않게 바꾼다.</summary>
        public static string Folder { get; set; } = Path.GetFullPath(Path.Combine(
            Application.isEditor ? Path.Combine(Application.dataPath, "..") : Application.persistentDataPath, "DevNotes"));

        /// <summary>대사는 이 순서로 나온다.</summary>
        public IReadOnlyList<DevNote> Notes => file.Notes;

        public DevNote Find(int id)
        {
            return file.Notes.Find(note => note.Id == id);
        }

        public void Reload()
        {
            string path = Path.Combine(folder, FileName);
            if (!File.Exists(path))
            {
                file = new NoteFile();
                return;
            }

            try
            {
                file = JsonUtility.FromJson<NoteFile>(File.ReadAllText(path)) ?? new NoteFile();
            }
            catch (ArgumentException error)
            {
                // 손으로 고치다 깨진 파일을 빈 기록으로 덮어쓰지 않게 따로 남겨 둔다.
                File.Copy(path, Path.Combine(folder, BrokenName), true);
                Debug.LogError($"개발자 기록을 읽지 못해 {BrokenName}으로 남겨 두었다: {error.Message}");
                file = new NoteFile();
            }
        }

        /// <summary>기록을 더하고 번호를 매긴다. beside를 주면 그 기록 바로 앞(before)이나 뒤에 끼운다.</summary>
        public void Add(DevNote note, byte[] shot, DevNote beside = null, bool before = false)
        {
            Reload();
            int id = 1;
            foreach (DevNote old in file.Notes)
            {
                id = Math.Max(id, old.Id + 1);
            }

            // 파일이 깨져 번호를 처음부터 다시 매겨도, 깨진 기록이 가리키는 사진은 덮어쓰지 않는다.
            while (File.Exists(Path.Combine(folder, ShotPath(id))))
            {
                id += 1;
            }

            note.Register(id, shot != null ? ShotPath(id) : "");
            int besideIndex = beside != null ? file.Notes.FindIndex(old => old.Id == beside.Id) : -1;
            file.Notes.Insert(besideIndex < 0 ? file.Notes.Count : before ? besideIndex : besideIndex + 1, note);
            if (shot != null)
            {
                Directory.CreateDirectory(Path.Combine(folder, ShotFolder));
                File.WriteAllBytes(Path.Combine(folder, ShotPath(id)), shot);
            }

            Save();
        }

        /// <summary>같은 번호의 기록을 고친 것으로 바꾼다.</summary>
        public void Replace(DevNote note)
        {
            Reload();
            int index = file.Notes.FindIndex(old => old.Id == note.Id);
            if (index >= 0)
            {
                file.Notes[index] = note;
                Save();
            }
        }

        public void Remove(int id)
        {
            Reload();
            DevNote note = Find(id);
            if (note == null)
            {
                return;
            }

            file.Notes.Remove(note);
            Save();
            if (note.Shot.Length > 0)
            {
                File.Delete(Path.Combine(folder, ShotPath(id)));
            }
        }

        private static string ShotPath(int id)
        {
            return $"{ShotFolder}/{id:000}.jpg";
        }

        private void Save()
        {
            Directory.CreateDirectory(folder);
            File.WriteAllText(Path.Combine(folder, FileName), JsonUtility.ToJson(file, true));
        }
    }
}
