using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using MiniPandoras.Dialogue;
using MiniPandoras.Field;
using MiniPandoras.Story;
using MiniPandoras.World;
using UnityEngine;

namespace MiniPandoras.DevMode
{
    /// <summary>
    /// 기록해 둔 대사를 게임에 덮어 보인다. 대본 파일은 고치지 않는다.
    /// 고친 대사는 원래 대사 대신, 임시 대사는 그 앞뒤에 나오고, 칸에 건 임시 대사는 직접 걷다가 그 칸에 닿으면 나온다.
    /// 대본이 바뀌어 원래 글이 기록과 달라졌거나 끝난(done) 기록은 보이지 않는다. AI가 대본에 반영한 뒤 두 번 나오지 않게.
    /// </summary>
    public sealed class DevLines
    {
        // 임시 대사의 LineSource.Id. 대본의 「덩어리#줄 번호」와 겹치지 않는다.
        private const string NotePrefix = "note:";
        private const string SpotPrefix = "dev:";
        private const int GuessLimit = 6;

        private static readonly Regex NumberedPlace = new Regex(@"\\\{\d+}");

        private readonly DevNoteStore store;
        private readonly StoryDirector director;

        public DevLines(DevNoteStore store, StoryDirector director)
        {
            this.store = store;
            this.director = director;
        }

        private int Chapter => director.Session.State.Chapter;
        private string Map => director.MapTravel.CurrentMap.Id;

        /// <summary><see cref="Conversation.Rewrite"/>에 꽂는다: 이 대사 대신 차례로 보일 대사들.</summary>
        public IReadOnlyList<DialogueLine> Rewrite(DialogueLine line)
        {
            DevNote spot = NoteOf(line);
            if (spot != null)
            {
                List<DevNote> spots = SpotsLike(spot.Moment);
                return spots.Count > 0 ? spots.ConvertAll(LineOf) : new List<DialogueLine> { line };
            }

            var shown = new List<DialogueLine>();
            AddLines(shown, DevNoteKind.Before, line);
            DevNote edit = EditOf(line);
            shown.Add(edit != null ? Edited(line, edit) : line);
            AddLines(shown, DevNoteKind.After, line);
            return shown;
        }

        /// <summary>그 대사가 임시 대사면 그 기록. 아니면 null.</summary>
        public DevNote NoteOf(DialogueLine line)
        {
            string id = SourceOf(line).Id;
            return id != null && id.StartsWith(NotePrefix) ? store.Find(int.Parse(id.Substring(NotePrefix.Length))) : null;
        }

        /// <summary>그 대사를 고쳐 둔 기록. 여럿이면 나중 것이다.</summary>
        public DevNote EditOf(DialogueLine line)
        {
            return store.Notes.LastOrDefault(note => note.Kind == DevNoteKind.Edit && IsAt(note, line));
        }

        /// <summary>그 대사가 적힌 곳. 코드가 글만 띄운 대사는 id 없이 글만 있다.</summary>
        public static LineSource SourceOf(DialogueLine line)
        {
            return line.Source ?? new LineSource(null, line.Text);
        }

        /// <summary>같은 글이 있는 대본 줄들. 코드가 글만 띄운 대사를 AI가 찾을 수 있게 적어 둔다.</summary>
        public string Guess(DialogueLine line)
        {
            LineSource source = SourceOf(line);
            if (source.Id != null)
            {
                return "";
            }

            var found = new List<string>();
            foreach (string block in GameText.Ids)
            {
                IReadOnlyList<ScriptLine> lines = GameText.Block(block);
                for (int i = 0; i < lines.Count && found.Count < GuessLimit; i++)
                {
                    if (Matches(lines[i].Text, source.Text))
                    {
                        found.Add(GameText.LineId(block, i));
                    }
                }
            }

            return string.Join(", ", found);
        }

        /// <summary>지금 맵의 칸에 건 임시 대사들을 트리거로 놓는다. 맵을 새로 띄울 때마다 부른다(그때 트리거가 모두 지워진다).</summary>
        public void PlaceSpots()
        {
            foreach (DevNote note in store.Notes)
            {
                if (note.Kind == DevNoteKind.Spot && !note.IsDone && note.Moment.Chapter == Chapter && note.Moment.Map == Map)
                {
                    PlaceSpot(note.Moment);
                }
            }
        }

        /// <summary>놓아 둔 트리거를 거둔다(개발자 모드를 끌 때).</summary>
        public void RemoveSpots()
        {
            foreach (DevNote note in store.Notes)
            {
                director.Exploration.RemoveTrigger(TriggerId(note.Moment.Cell));
            }
        }

        public void PlaceSpot(DevMoment moment)
        {
            Vector2Int spot = moment.Cell;
            director.Exploration.AddTrigger(new FieldTrigger(TriggerId(spot), TriggerKind.Step, cell => cell == spot, () => SaySpot(moment), once: true));
        }

        /// <summary>그 칸에 건 임시 대사를 차례로 한다. 모두 지웠으면 아무 말도 하지 않는다.</summary>
        public IEnumerator SaySpot(DevMoment moment)
        {
            List<DevNote> spots = SpotsLike(moment);
            if (spots.Count > 0)
            {
                yield return director.Conversation.Say(LineOf(spots[0]));
            }
        }

        private static string TriggerId(Vector2Int cell)
        {
            return $"{SpotPrefix}{cell.x},{cell.y}";
        }

        private List<DevNote> SpotsLike(DevMoment moment)
        {
            return store.Notes.Where(note => note.Kind == DevNoteKind.Spot && !note.IsDone && note.Moment.IsSamePlace(moment)).ToList();
        }

        private void AddLines(List<DialogueLine> shown, DevNoteKind kind, DialogueLine line)
        {
            foreach (DevNote note in store.Notes)
            {
                if (note.Kind == kind && IsAt(note, line))
                {
                    shown.Add(LineOf(note));
                }
            }
        }

        /// <summary>
        /// 그 기록이 이 대사에 걸렸는지. 대본 줄은 번호와 글이 모두 같아야 하고, 어디서 왔는지 모르는 대사는 같은 장·맵에서 같은 인물이 같은 말을 할 때다.
        /// </summary>
        private bool IsAt(DevNote note, DialogueLine line)
        {
            LineSource source = SourceOf(line);
            DevMoment moment = note.Moment;
            if (note.IsDone || moment.LineText != source.Text || moment.LineId != (source.Id ?? ""))
            {
                return false;
            }

            return source.Id != null || (moment.LineSpeaker == (line.SpeakerId ?? "") && moment.Chapter == Chapter && moment.Map == Map);
        }

        private DialogueLine LineOf(DevNote note)
        {
            return Spoken(note).WithSource(new LineSource(NotePrefix + note.Id, note.Text));
        }

        /// <summary>고친 대사. 말하는 이가 그대로면 이름표와 일러스트도 원래 대사의 것을 쓴다(「???」로 부르는 장면처럼).</summary>
        private DialogueLine Edited(DialogueLine line, DevNote note)
        {
            return note.Speaker == (line.SpeakerId ?? "") ? line.WithText(NameFill.Fill(note.Text, director.HeroName), note.Style) : Spoken(note);
        }

        private DialogueLine Spoken(DevNote note)
        {
            return note.Speaker.Length == 0 ? director.Narration(note.Text) : director.Line(note.Speaker, note.Text, null, note.Style);
        }

        private bool Matches(string script, string shown)
        {
            if (script == shown)
            {
                return true;
            }

            // 「{0}을 얻었다」처럼 코드가 채우는 자리는 무엇이든 맞는다. 채울 자리만 있는 글은 모든 글과 맞아 버리므로 뺀다.
            string pattern = NumberedPlace.Replace(Regex.Escape(NameFill.Fill(script, director.HeroName)), ".+");
            return pattern.Replace(".+", "").Trim().Length > 0 && Regex.IsMatch(shown, $"^{pattern}$", RegexOptions.Singleline);
        }
    }
}
