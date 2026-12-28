using MiniPandoras.World;
using UnityEditor;

namespace MiniPandoras.Editor.Field
{
    /// <summary>
    /// 필드 노멀맵을 한꺼번에 켜고 끄는 메뉴. 노멀맵을 구운 맵(지금은 hillia)을 예전 화면과 견줄 때 쓴다.
    /// 끈 상태는 저장되지 않아 에디터를 다시 열면 켜져 있다.
    /// </summary>
    internal static class NormalMapsMenu
    {
        private const string MenuPath = "MiniPandoras/Field Normal Maps";

        [MenuItem(MenuPath)]
        private static void Toggle()
        {
            NormalMaps.Enabled = !NormalMaps.Enabled;
        }

        [MenuItem(MenuPath, true)]
        private static bool ShowState()
        {
            Menu.SetChecked(MenuPath, NormalMaps.Enabled);
            return true;
        }
    }
}
