using System;
using System.Collections.Generic;
using MiniPandoras.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using static MiniPandoras.Dialogue.GameText;

namespace MiniPandoras.DevMode
{
    /// <summary>개발자 모드의 목록 창: 지금까지 쓴 것을 새것부터 보이고, 누르면 그 기록을 고친다.</summary>
    public sealed class DevListWindow : MonoBehaviour
    {
        [SerializeField] private WindowMotion window;
        [SerializeField] private Button closeButton;
        [SerializeField] private TMP_Text count;
        [SerializeField] private GameObject empty;
        [SerializeField] private ScrollRect scroll;
        [Tooltip("기록마다 이 줄을 복제한다")]
        [SerializeField] private DevNoteRow rowTemplate;

        private readonly List<DevNoteRow> rows = new List<DevNoteRow>();
        private readonly List<int> ids = new List<int>();

        /// <summary>그 번호의 기록을 눌렀다.</summary>
        public event Action<int> Picked;
        public event Action Cancelled;

        /// <param name="describe">기록이 어느 시점의 것인지 한 줄</param>
        public void Show(IReadOnlyList<DevNote> notes, Func<DevMoment, string> describe)
        {
            ids.Clear();
            int done = 0;
            for (int i = notes.Count - 1; i >= 0; i--)
            {
                DevNote note = notes[i];
                done += note.IsDone ? 1 : 0;
                Row(ids.Count).Show(note.IsDone ? T("dev.done") : KindLabel(note.Kind), describe(note.Moment), Preview(note), note.IsDone);
                ids.Add(note.Id);
            }

            for (int i = 0; i < rows.Count; i++)
            {
                rows[i].gameObject.SetActive(i < ids.Count);
            }

            empty.SetActive(notes.Count == 0);
            count.text = T("dev.count", notes.Count - done, done);
            window.Open();
            scroll.verticalNormalizedPosition = 1f;
        }

        public void Hide()
        {
            window.Close();
        }

        /// <summary>쓴 글 한 줄. 줄바꿈은 빈칸으로 잇는다.</summary>
        private static string Preview(DevNote note)
        {
            string written = note.Kind == DevNoteKind.Pin ? note.Memo : note.Text;
            return string.IsNullOrWhiteSpace(written) ? T("dev.noMemo") : written.Replace('\n', ' ');
        }

        private static string KindLabel(DevNoteKind kind)
        {
            switch (kind)
            {
                case DevNoteKind.Edit:
                    return T("dev.kind.edit");
                case DevNoteKind.Before:
                    return T("dev.kind.before");
                case DevNoteKind.After:
                    return T("dev.kind.after");
                case DevNoteKind.Spot:
                    return T("dev.kind.spot");
                default:
                    return T("dev.kind.pin");
            }
        }

        private DevNoteRow Row(int index)
        {
            while (rows.Count <= index)
            {
                int number = rows.Count;
                DevNoteRow row = Instantiate(rowTemplate, rowTemplate.transform.parent);
                row.Pressed += () => Picked?.Invoke(ids[number]);
                rows.Add(row);
            }

            return rows[index];
        }

        private void Awake()
        {
            rowTemplate.gameObject.SetActive(false);
            closeButton.onClick.AddListener(() => Cancelled?.Invoke());
        }
    }
}
