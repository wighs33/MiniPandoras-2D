using System;
using MiniPandoras.Dialogue;
using UnityEngine;

namespace MiniPandoras.DevMode
{
    public enum DevNoteKind
    {
        /// <summary>있는 대사를 고친다.</summary>
        Edit,
        /// <summary>있는 대사 앞에 임시 대사를 더한다.</summary>
        Before,
        /// <summary>있는 대사 뒤에 임시 대사를 더한다.</summary>
        After,
        /// <summary>직접 걷는 동안 그 칸에 닿으면 나오는 임시 대사.</summary>
        Spot,
        /// <summary>그 시점에 걸어 둔 메모.</summary>
        Pin,
    }

    /// <summary>
    /// 기록을 남긴 시점: 몇 장, 어느 맵의 어느 칸, 무엇을 하던 중이고 어떤 대사가 떠 있었는지(없으면 마지막으로 나온 대사).
    /// 파일을 읽는 AI가 대본과 장 코드에서 그 자리를 찾을 수 있게 적는다.
    /// </summary>
    [Serializable]
    public sealed class DevMoment
    {
        [SerializeField] private string time = "";
        [SerializeField] private int chapter;
        [SerializeField] private string chapterTitle = "";
        [SerializeField] private string map = "";
        [SerializeField] private string mapName = "";
        [Tooltip("주인공이 선 칸(웹게임 칸 좌표)")]
        [SerializeField] private Vector2Int cell;
        [Tooltip("cutscene, field, battle, glider, cutin:장면 이름")]
        [SerializeField] private string doing = "";
        [Tooltip("대사가 떠 있었는지. 아니면 아래 대사는 마지막으로 지나간 대사다")]
        [SerializeField] private bool lineOpen;
        [Tooltip("대본의 「덩어리#줄 번호」. 코드가 글만 띄운 대사면 비어 있다")]
        [SerializeField] private string lineId = "";
        [Tooltip("lineId가 비었을 때, 같은 글이 있는 대본 줄들")]
        [SerializeField] private string lineGuess = "";
        [SerializeField] private string lineSpeaker = "";
        [Tooltip("이름 자리를 채우기 전의 원래 글")]
        [SerializeField] private string lineText = "";

        public DevMoment(int chapter, string chapterTitle, string map, string mapName, Vector2Int cell, string doing)
        {
            time = DateTime.Now.ToString("yyyy-MM-dd HH:mm");
            this.chapter = chapter;
            this.chapterTitle = chapterTitle;
            this.map = map;
            this.mapName = mapName;
            this.cell = cell;
            this.doing = doing;
        }

        public int Chapter => chapter;
        public string ChapterTitle => chapterTitle;
        public string Map => map;
        public string MapName => mapName;
        public Vector2Int Cell => cell;
        public string LineId => lineId;
        public string LineSpeaker => lineSpeaker;
        public string LineText => lineText;

        /// <summary>그때의 대사를 적는다. source의 id가 비었으면 guess에 같은 글이 있는 대본 줄을 준다.</summary>
        public void SetLine(LineSource source, string speaker, bool open, string guess)
        {
            lineId = source.Id ?? "";
            lineText = source.Text ?? "";
            lineSpeaker = speaker ?? "";
            lineOpen = open;
            lineGuess = guess ?? "";
        }

        public bool IsSamePlace(DevMoment other)
        {
            return chapter == other.chapter && map == other.map && cell == other.cell;
        }
    }

    /// <summary>개발자 모드에서 남긴 것 하나: 대사 고침, 임시 대사, 핀. 사람이 쓰고 AI가 읽어 반영한 뒤 상태를 done으로 바꾼다.</summary>
    [Serializable]
    public sealed class DevNote
    {
        private const string Open = "open";
        private const string Done = "done";

        [SerializeField] private int id;
        [Tooltip("Edit, Before, After, Spot, Pin")]
        [SerializeField] private string kind = "";
        [Tooltip("open: 아직, done: 게임에 반영함(게임은 더 보이지 않는다)")]
        [SerializeField] private string status = Open;
        [SerializeField] private DevMoment moment;
        [Header("대사(Edit, Before, After, Spot)")]
        [Tooltip("화자 에셋의 id. 비면 해설이다")]
        [SerializeField] private string speaker = "";
        [Tooltip("Say, Thought, Shout, Narration")]
        [SerializeField] private string style = nameof(LineStyle.Say);
        [SerializeField] private string text = "";
        [Header("핀")]
        [SerializeField] private string memo = "";
        [Tooltip("그때의 화면 사진(DevNotes 폴더에서)")]
        [SerializeField] private string shot = "";
        [Tooltip("AI가 어떻게 반영했는지 적는 칸")]
        [SerializeField] private string result = "";

        public DevNote(DevNoteKind kind, DevMoment moment)
        {
            this.kind = kind.ToString();
            this.moment = moment;
        }

        public int Id => id;
        public DevNoteKind Kind => Enum.TryParse(kind, out DevNoteKind parsed) ? parsed : DevNoteKind.Pin;
        public bool IsDone => status == Done;
        public DevMoment Moment => moment;
        public string Speaker => speaker;
        public LineStyle Style => Enum.TryParse(style, out LineStyle parsed) ? parsed : LineStyle.Say;
        public string Text => text;
        public string Memo => memo;
        public string Shot => shot;
        public string Result => result;

        /// <summary>대사를 적는다. 끝난 기록을 고치면 다시 할 일이 된다.</summary>
        public void WriteLine(string speaker, LineStyle style, string text)
        {
            this.speaker = speaker ?? "";
            this.style = style.ToString();
            this.text = text;
            Reopen();
        }

        public void WriteMemo(string memo)
        {
            this.memo = memo;
            Reopen();
        }

        internal void Register(int id, string shot)
        {
            this.id = id;
            this.shot = shot;
        }

        private void Reopen()
        {
            status = Open;
            result = "";
        }
    }
}
