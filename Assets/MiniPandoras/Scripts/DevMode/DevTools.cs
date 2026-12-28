using System;
using System.Collections;
using System.Collections.Generic;
using MiniPandoras.App;
using MiniPandoras.Controls;
using MiniPandoras.Dialogue;
using MiniPandoras.Input;
using MiniPandoras.Story;
using MiniPandoras.UI;
using MiniPandoras.World;
using UnityEngine;
using UnityEngine.UI;
using static MiniPandoras.Dialogue.GameText;

namespace MiniPandoras.DevMode
{
    /// <summary>
    /// 개발자 모드(임시, 개발 빌드에서만). 게임 메뉴를 열면 왼쪽 아래에 켜고 끄는 버튼이 보이고, 켜 두면 화면 왼쪽에 도구 셋이 뜬다.
    /// - 대사: 떠 있는(또는 방금 지나간) 대사를 고치거나 앞뒤에 임시 대사를 더한다. 직접 걷는 중이면 지금 칸에 임시 대사를 건다. 저장하면 곧바로 게임에 덮어 보인다.
    /// - 핀: 지금 시점을 화면 사진과 함께 걸어 두고 메모를 쓴다.
    /// - 목록: 쓴 것을 다시 보고 고치거나 지운다.
    /// 쓴 것은 <see cref="DevNoteStore"/>의 파일에 남고, 사용자가 부탁하면 AI가 그 파일을 읽어 대본과 코드에 반영한다(ARCHITECTURE.md 「개발자 모드」).
    /// 창이 열린 동안은 시간과 입력을 멈춘다. 대화창은 시간이 멈춰도 행동 키로 넘어가서, 글을 치는 키가 대사를 넘기지 않게.
    /// </summary>
    public sealed class DevTools : MonoBehaviour
    {
        public const string Key = "MiniPandoras.DevMode";
        private const string OnMark = "on";
        private const int ShotQuality = 90;

        [SerializeField] private StoryDirector director;
        [SerializeField] private TitleView title;
        [SerializeField] private CutsceneSkip skip;
        [SerializeField] private PlayerInputReader input;
        [Tooltip("메뉴가 열려 있을 때만 보이는 켜기·끄기 버튼")]
        [SerializeField] private DevChoice toggle;
        [Header("도구")]
        [SerializeField] private GameObject tools;
        [SerializeField] private Button pinButton;
        [SerializeField] private Button lineButton;
        [SerializeField] private Button listButton;
        [Header("창")]
        [SerializeField] private DevPinWindow pinWindow;
        [SerializeField] private DevLineWindow lineWindow;
        [SerializeField] private DevListWindow listWindow;

        private DevNoteStore store;
        private DevLines lines;
        // 마지막으로 화면에 나온 대사와, 그때 이야기가 낸 원래 대사.
        private DialogueLine? shownLine;
        private DialogueLine askedLine;

        // 창이 열린 동안의 것: 멈추기 전의 시간 배율, 그때의 시점과 사진, 고치는 기록(새로 쓰는 중이면 null).
        private bool paused;
        private float scaleBeforePause = 1f;
        private DevMoment moment;
        private byte[] shot;
        private DevNote editing;
        private bool fromList;
        // 새로 건 칸의 임시 대사. 창을 닫으면 바로 한 번 보인다.
        private DevMoment spotToPlay;

        public bool IsOn { get; private set; }

        private Conversation Conversation => director.Conversation;

        private bool CanPlaceSpot => director.Controls.Mode == ControlMode.Field && director.Controls.HasControl
            && director.Exploration.IsExploring && !director.Exploration.IsBusy && !director.Combat.Encounters.InEncounter;

        private void Awake()
        {
            if (!Debug.isDebugBuild)
            {
                gameObject.SetActive(false);
                return;
            }

            store = new DevNoteStore(DevNoteStore.Folder);
            lines = new DevLines(store, director);
            pinWindow.gameObject.SetActive(false);
            lineWindow.gameObject.SetActive(false);
            listWindow.gameObject.SetActive(false);
            tools.SetActive(false);
            toggle.gameObject.SetActive(false);

            toggle.Pressed += Toggle;
            pinButton.onClick.AddListener(() => StartCoroutine(Pause(OpenNewPin)));
            lineButton.onClick.AddListener(() => StartCoroutine(Pause(OpenShownLine)));
            listButton.onClick.AddListener(() => StartCoroutine(Pause(OpenList)));
            pinWindow.Saved += SavePin;
            pinWindow.Deleted += Delete;
            pinWindow.Cancelled += CloseEditor;
            lineWindow.Saved += SaveLine;
            lineWindow.Deleted += Delete;
            lineWindow.Cancelled += CloseEditor;
            listWindow.Picked += OpenNote;
            listWindow.Cancelled += Resume;
        }

        private void OnEnable()
        {
            if (lines == null)
            {
                return;
            }

            Conversation.LineShown += OnLineShown;
            director.MapTravel.MapLoaded += OnMapLoaded;
            SetOn(PlayerPrefs.GetString(Key) == OnMark);
        }

        private void OnDisable()
        {
            if (lines == null)
            {
                return;
            }

            Conversation.LineShown -= OnLineShown;
            director.MapTravel.MapLoaded -= OnMapLoaded;
            Conversation.Rewrite = null;
            // 시간 배율은 장면을 다시 열어도 남는다.
            if (paused)
            {
                Time.timeScale = scaleBeforePause;
            }
        }

        private void Update()
        {
            Show(toggle.gameObject, director.Menu.IsOpen);
            Show(tools, IsOn && !paused && !title.IsOpen && !director.Menu.IsOpen);
            lineButton.interactable = shownLine.HasValue || CanPlaceSpot;
        }

        private static void Show(GameObject target, bool shown)
        {
            if (target.activeSelf != shown)
            {
                target.SetActive(shown);
            }
        }

        private void Toggle()
        {
            SetOn(!IsOn);
            PlayerPrefs.SetString(Key, IsOn ? OnMark : "");
        }

        public void SetOn(bool on)
        {
            IsOn = on;
            toggle.Text = on ? T("dev.turnOff") : T("dev.turnOn");
            toggle.SetPicked(on);
            if (on)
            {
                store.Reload();
                Conversation.Rewrite = lines.Rewrite;
                if (director.MapTravel.CurrentMap != null)
                {
                    lines.PlaceSpots();
                }
            }
            else
            {
                Conversation.Rewrite = null;
                lines.RemoveSpots();
            }

            Conversation.Refresh();
        }

        private void OnLineShown(DialogueLine line)
        {
            shownLine = line;
            askedLine = Conversation.Asked;
        }

        private void OnMapLoaded(GameMap map)
        {
            if (IsOn)
            {
                lines.PlaceSpots();
            }
        }

        // ── 멈추고 다시 흐르기 ─────────────────────────────────

        /// <summary>게임을 멈추고, 도구를 치운 화면을 찍어 둔 뒤 창을 연다.</summary>
        private IEnumerator Pause(Action open)
        {
            if (paused)
            {
                yield break;
            }

            // 건너뛰기가 올려 둔 빠르기를 기억하지 않게 건너뛰기부터 멈춘다(GameMenu와 같다).
            skip.Stop();
            paused = true;
            scaleBeforePause = Time.timeScale;
            Time.timeScale = 0f;
            input.enabled = false;
            tools.SetActive(false);
            store.Reload();
            editing = null;
            fromList = false;
            spotToPlay = null;
            moment = TakeMoment();
            yield return new WaitForEndOfFrame();
            shot = TakeShot();
            open();
        }

        private void Resume()
        {
            pinWindow.Hide();
            lineWindow.Hide();
            listWindow.Hide();
            Time.timeScale = scaleBeforePause;
            input.enabled = true;
            paused = false;
            shot = null;
            Conversation.Refresh();
            if (spotToPlay != null)
            {
                StartCoroutine(director.Exploration.RunBusy(lines.SaySpot(spotToPlay)));
            }
        }

        /// <summary>쓰던 창을 닫는다. 목록에서 열었으면 목록으로 돌아간다.</summary>
        private void CloseEditor()
        {
            if (!fromList)
            {
                Resume();
                return;
            }

            pinWindow.Hide();
            lineWindow.Hide();
            OpenList();
        }

        private DevMoment TakeMoment()
        {
            GameMap map = director.MapTravel.CurrentMap;
            int chapter = director.Session.State.Chapter;
            string mapName = director.Field.MapNames.TryGetValue(map.Id, out string renamed) ? renamed : map.DisplayName;
            var taken = new DevMoment(chapter, $"{ChapterTitles.Label(chapter)} {ChapterTitles.Title(chapter)}", map.Id, mapName, director.Exploration.HeroCell(), Doing());
            if (shownLine.HasValue)
            {
                taken.SetLine(DevLines.SourceOf(askedLine), askedLine.SpeakerId, Conversation.IsShowingLine, lines.Guess(askedLine));
            }

            return taken;
        }

        /// <summary>무엇을 하던 중인지. 파일을 읽는 AI를 위한 낱말이라 화면에는 보이지 않는다.</summary>
        private string Doing()
        {
            if (director.CutInView.Stage != null)
            {
                return "cutin:" + director.CutInView.ShotName;
            }

            if (director.Combat.Encounters.InEncounter)
            {
                return "battle";
            }

            return director.Controls.Mode.ToString().ToLowerInvariant();
        }

        private static byte[] TakeShot()
        {
            Texture2D picture = ScreenCapture.CaptureScreenshotAsTexture();
            byte[] bytes = picture.EncodeToJPG(ShotQuality);
            Destroy(picture);
            return bytes;
        }

        // ── 창 열기 ────────────────────────────────────────────

        private void OpenNewPin()
        {
            pinWindow.Show(Describe(moment), "", false);
        }

        private void OpenList()
        {
            fromList = false;
            listWindow.Show(store.Notes, Describe);
        }

        private void OpenNote(int id)
        {
            editing = store.Find(id);
            fromList = true;
            listWindow.Hide();
            if (editing.Kind == DevNoteKind.Pin)
            {
                pinWindow.Show(Describe(editing.Moment), editing.Memo, true);
                return;
            }

            var draft = new DevLineDraft(editing.Speaker, editing.Style, editing.Text);
            ShowLineWindow(new DevLineRequest
            {
                Place = Describe(editing.Moment),
                Original = editing.Moment.LineText,
                Hint = editing.Result,
                Kinds = new[] { editing.Kind },
                Selected = editing.Kind,
                Edit = draft,
                Added = draft,
                CanDelete = true,
            });
        }

        /// <summary>떠 있는 대사(없으면 방금 지나간 대사)를 고치거나 앞뒤에 더할 창을 연다. 임시 대사가 떠 있으면 그 기록을 고친다.</summary>
        private void OpenShownLine()
        {
            var kinds = new List<DevNoteKind>();
            DevLineDraft edit = null;
            if (shownLine.HasValue)
            {
                editing = lines.NoteOf(shownLine.Value) ?? lines.EditOf(askedLine);
                edit = editing != null
                    ? new DevLineDraft(editing.Speaker, editing.Style, editing.Text)
                    : new DevLineDraft(askedLine.SpeakerId, askedLine.Style, moment.LineText);
                kinds.Add(DevNoteKind.Edit);
                if (!Conversation.IsChoosing)
                {
                    kinds.Add(DevNoteKind.Before);
                    kinds.Add(DevNoteKind.After);
                }
            }

            if (CanPlaceSpot)
            {
                kinds.Add(DevNoteKind.Spot);
            }

            ShowLineWindow(new DevLineRequest
            {
                Place = Describe(moment),
                Original = moment.LineText,
                Hint = Conversation.IsChoosing ? T("dev.hint.choosing") : Conversation.IsShowingLine ? "" : CanPlaceSpot ? T("dev.hint.spot") : T("dev.hint.passed"),
                Kinds = kinds,
                Selected = Conversation.IsShowingLine ? DevNoteKind.Edit : CanPlaceSpot ? DevNoteKind.Spot : DevNoteKind.After,
                Edit = edit,
                Added = new DevLineDraft(shownLine?.SpeakerId ?? StoryDirector.HeroId, LineStyle.Say, ""),
                CanDelete = editing != null,
            });
        }

        private void ShowLineWindow(DevLineRequest request)
        {
            lineWindow.Show(request, director.Speakers, director.HeroName);
        }

        private static string Describe(DevMoment moment)
        {
            return T("dev.place", moment.ChapterTitle, moment.MapName, moment.Cell.x, moment.Cell.y);
        }

        // ── 저장 ───────────────────────────────────────────────

        private void SavePin(string memo)
        {
            if (editing != null)
            {
                editing.WriteMemo(memo);
                store.Replace(editing);
            }
            else
            {
                var pin = new DevNote(DevNoteKind.Pin, moment);
                pin.WriteMemo(memo);
                store.Add(pin, shot);
            }

            CloseEditor();
        }

        private void SaveLine(DevNoteKind kind, DevLineDraft draft)
        {
            if (editing != null && (fromList || kind == DevNoteKind.Edit))
            {
                editing.WriteLine(draft.Speaker, draft.Style, draft.Text);
                store.Replace(editing);
            }
            else if (kind != DevNoteKind.Edit || !IsUnchanged(draft))
            {
                AddLine(kind, draft);
            }

            CloseEditor();
        }

        private bool IsUnchanged(DevLineDraft draft)
        {
            return draft.Text == moment.LineText && draft.Speaker == moment.LineSpeaker && draft.Style == askedLine.Style;
        }

        /// <summary>새 대사를 더한다. 임시 대사 앞뒤에 더하면 그 임시 대사와 같은 자리에 순서만 앞뒤로 끼운다.</summary>
        private void AddLine(DevNoteKind kind, DevLineDraft draft)
        {
            DevNote beside = kind == DevNoteKind.Before || kind == DevNoteKind.After ? lines.NoteOf(shownLine.Value) : null;
            DevNote note = beside != null ? new DevNote(beside.Kind, beside.Moment) : new DevNote(kind, moment);
            note.WriteLine(draft.Speaker, draft.Style, draft.Text);
            store.Add(note, shot, beside, kind == DevNoteKind.Before);
            if (kind == DevNoteKind.Spot)
            {
                lines.PlaceSpot(moment);
                spotToPlay = moment;
            }
        }

        private void Delete()
        {
            store.Remove(editing.Id);
            CloseEditor();
        }
    }
}
