using MiniPandoras.Characters;

namespace MiniPandoras.Combat
{
    /// <summary>스킬을 쓰는 몸짓 하나. 이름은 스킬 id이고, 그 인물 시트에 같은 이름의 그림이 있다.</summary>
    public struct SkillMotion
    {
        public string Move;
        public int Frame;
    }

    /// <summary>
    /// 스킬을 쓰는 동안 몸 그림을 그 스킬의 모션으로 바꾼다. 무기 공격 모션과 따로라서 무엇을 들었든 같은 자세가 나온다.
    /// 그림만 바꾸고 규칙(피해, 무적, 이동)은 건드리지 않는다. 장마다 머무는 시간은 그림 옆의 json이 정한다.
    /// </summary>
    internal static class SkillMotions
    {
        /// <summary>모션을 시작한다. 그 모션의 그림이 없는 인물은 걷기 그림 그대로다.</summary>
        internal static void Begin(PlayerFighter p, string move)
        {
            if (p.Body.Sheet.TryGetMove(move, out CharacterSheet.MovePictures pictures) && pictures.IsTimed)
            {
                p.Motion = new SkillMotion { Move = move };
                Show(p, pictures, 0);
            }
        }

        /// <summary>한 모션이 다음 모션으로 넘어간다. 그사이 걷거나 치기 시작해 모션이 끊겼으면 그대로 둔다.</summary>
        internal static void Continue(PlayerFighter p, string from, string to)
        {
            if (p.Motion.HasValue && p.Motion.Value.Move == from)
            {
                Begin(p, to);
            }
        }

        internal static void Step(PlayerFighter p)
        {
            if (!p.Motion.HasValue)
            {
                return;
            }

            SkillMotion motion = p.Motion.Value;
            motion.Frame += 1;
            // 뛰어드는 동안에도 걷는 중으로 치므로, 스스로 걸을 때만 모션을 끊는다.
            bool walks = p.Body.IsWalking && !p.Dash.HasValue && !p.Gate.HasValue;
            if (!p.Body.Sheet.TryGetMove(motion.Move, out CharacterSheet.MovePictures pictures) || motion.Frame >= pictures.Length
                || (walks && motion.Frame >= pictures.WalkFrom))
            {
                End(p);
                return;
            }

            p.Motion = motion;
            Show(p, pictures, motion.Frame);
        }

        internal static void End(PlayerFighter p)
        {
            if (p.Motion.HasValue)
            {
                p.Motion = null;
                p.Body.Move = null;
            }
        }

        private static void Show(PlayerFighter p, CharacterSheet.MovePictures pictures, int frame)
        {
            p.Body.Move = pictures.Name;
            p.Body.MoveProgress = pictures.ProgressAt(frame);
        }
    }
}
