using System;
using System.Collections.Generic;
using MiniPandoras.Dialogue;
using MiniPandoras.Story;
using MiniPandoras.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using static MiniPandoras.Dialogue.GameText;

namespace MiniPandoras.DevMode
{
    /// <summary>쓰고 있는 대사: 화자(비면 해설), 말투, 글.</summary>
    public sealed class DevLineDraft
    {
        public DevLineDraft(string speaker, LineStyle style, string text)
        {
            Speaker = speaker ?? "";
            Style = style;
            Text = text;
        }

        public string Speaker { get; set; }
        public LineStyle Style { get; set; }
        public string Text { get; set; }
    }

    /// <summary>대사 창에 보일 것.</summary>
    public sealed class DevLineRequest
    {
        /// <summary>몇 장, 어느 맵인지.</summary>
        public string Place { get; set; }

        /// <summary>기준이 되는 원래 대사(없으면 빈 글).</summary>
        public string Original { get; set; }

        /// <summary>언제 보이는지 같은 도움말.</summary>
        public string Hint { get; set; }

        /// <summary>고를 수 있는 일들. 하나뿐이면 그것만 한다.</summary>
        public IReadOnlyList<DevNoteKind> Kinds { get; set; }
        public DevNoteKind Selected { get; set; }

        /// <summary>「고치기」의 글과 새로 더할 대사의 글. 칸을 오가도 쓰던 글이 섞이지 않게 따로 둔다.</summary>
        public DevLineDraft Edit { get; set; }
        public DevLineDraft Added { get; set; }
        public bool CanDelete { get; set; }
    }

    /// <summary>
    /// 개발자 모드의 대사 창: 지금 대사를 고치거나, 그 앞뒤나 지금 칸에 임시 대사를 더한다. 화자와 말투도 고른다.
    /// 무엇을 할 수 있는지와 저장은 <see cref="DevTools"/>가 정한다.
    /// </summary>
    public sealed class DevLineWindow : MonoBehaviour
    {
        // tabs와 styles의 순서.
        private static readonly DevNoteKind[] TabKinds = { DevNoteKind.Edit, DevNoteKind.Before, DevNoteKind.After, DevNoteKind.Spot };
        private static readonly LineStyle[] StyleOrder = { LineStyle.Say, LineStyle.Thought, LineStyle.Shout };

        [SerializeField] private WindowMotion window;
        [SerializeField] private Button closeButton;
        [SerializeField] private TMP_Text place;
        [SerializeField] private TMP_Text original;
        [SerializeField] private TMP_Text hint;
        [Tooltip("고치기, 앞에 더하기, 뒤에 더하기, 이 칸에 더하기")]
        [SerializeField] private DevChoice[] tabs = Array.Empty<DevChoice>();
        [SerializeField] private DevChoice speaker;
        [Tooltip("말, 속마음, 외침")]
        [SerializeField] private DevChoice[] styles = Array.Empty<DevChoice>();
        [SerializeField] private TMP_InputField field;
        [SerializeField] private Button saveButton;
        [SerializeField] private Button deleteButton;
        [Header("화자 고르기")]
        [SerializeField] private GameObject picker;
        [Tooltip("화자마다 이 칸을 복제한다")]
        [SerializeField] private DevChoice speakerCell;

        private readonly List<(string id, DevChoice cell)> cells = new List<(string id, DevChoice cell)>();
        private DevLineRequest request;
        private DevNoteKind kind;

        public event Action<DevNoteKind, DevLineDraft> Saved;
        public event Action Deleted;
        public event Action Cancelled;

        private DevLineDraft Draft => kind == DevNoteKind.Edit ? request.Edit : request.Added;

        public void Show(DevLineRequest request, IReadOnlyList<Speaker> speakers, string heroName)
        {
            this.request = request;
            if (cells.Count == 0)
            {
                FillPicker(speakers, heroName);
            }

            place.text = request.Place;
            original.text = request.Original;
            hint.text = request.Hint;
            deleteButton.gameObject.SetActive(request.CanDelete);
            for (int i = 0; i < tabs.Length; i++)
            {
                tabs[i].gameObject.SetActive(Contains(request.Kinds, TabKinds[i]));
            }

            picker.SetActive(false);
            window.Open();
            SelectKind(request.Selected);
        }

        public void Hide()
        {
            window.Close();
        }

        private void SelectKind(DevNoteKind picked)
        {
            kind = picked;
            for (int i = 0; i < tabs.Length; i++)
            {
                tabs[i].SetPicked(TabKinds[i] == kind);
            }

            field.text = Draft.Text;
            ShowDraft();
            field.ActivateInputField();
            field.MoveTextEnd(false);
        }

        private void ShowDraft()
        {
            bool narrates = Draft.Speaker.Length == 0;
            foreach ((string id, DevChoice cell) in cells)
            {
                cell.SetPicked(id == Draft.Speaker);
                if (id == Draft.Speaker)
                {
                    speaker.Text = cell.Text;
                }
            }

            for (int i = 0; i < styles.Length; i++)
            {
                styles[i].gameObject.SetActive(!narrates);
                styles[i].SetPicked(Draft.Style == StyleOrder[i]);
            }

            saveButton.interactable = !string.IsNullOrWhiteSpace(Draft.Text);
        }

        private void PickSpeaker(string id)
        {
            Draft.Speaker = id;
            if (id.Length == 0)
            {
                Draft.Style = LineStyle.Narration;
            }
            else if (Draft.Style == LineStyle.Narration)
            {
                Draft.Style = LineStyle.Say;
            }

            picker.SetActive(false);
            ShowDraft();
        }

        private void PickStyle(LineStyle style)
        {
            Draft.Style = style;
            ShowDraft();
        }

        private void OnTyped(string text)
        {
            Draft.Text = text;
            saveButton.interactable = !string.IsNullOrWhiteSpace(text);
        }

        /// <summary>해설과 모든 화자를 칸으로 세운다. 이름이 겹치는 화자(디엘, 어린 디엘의 다른 모습)는 id를 함께 적는다.</summary>
        private void FillPicker(IReadOnlyList<Speaker> speakers, string heroName)
        {
            var names = new Dictionary<string, int>();
            foreach (Speaker one in speakers)
            {
                names[NameOf(one, heroName)] = names.TryGetValue(NameOf(one, heroName), out int count) ? count + 1 : 1;
            }

            AddCell("", T("dev.narrator"));
            foreach (Speaker one in speakers)
            {
                string name = NameOf(one, heroName);
                AddCell(one.Id, names[name] > 1 ? $"{name} {one.Id}" : name);
            }

            speakerCell.gameObject.SetActive(false);
        }

        private static string NameOf(Speaker speaker, string heroName)
        {
            return string.IsNullOrEmpty(speaker.DisplayName) ? heroName : speaker.DisplayName;
        }

        private void AddCell(string id, string name)
        {
            DevChoice cell = Instantiate(speakerCell, speakerCell.transform.parent);
            cell.Text = name;
            cell.Pressed += () => PickSpeaker(id);
            cells.Add((id, cell));
        }

        private static bool Contains(IReadOnlyList<DevNoteKind> kinds, DevNoteKind wanted)
        {
            foreach (DevNoteKind one in kinds)
            {
                if (one == wanted)
                {
                    return true;
                }
            }

            return false;
        }

        private void Awake()
        {
            for (int i = 0; i < tabs.Length; i++)
            {
                DevNoteKind tab = TabKinds[i];
                tabs[i].Pressed += () => SelectKind(tab);
            }

            for (int i = 0; i < styles.Length; i++)
            {
                LineStyle style = StyleOrder[i];
                styles[i].Pressed += () => PickStyle(style);
            }

            speaker.Pressed += () => picker.SetActive(!picker.activeSelf);
            field.onValueChanged.AddListener(OnTyped);
            closeButton.onClick.AddListener(() => Cancelled?.Invoke());
            saveButton.onClick.AddListener(() => Saved?.Invoke(kind, Draft));
            deleteButton.onClick.AddListener(() => Deleted?.Invoke());
        }
    }
}
