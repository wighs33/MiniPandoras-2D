using UnityEngine;
using UnityEngine.Rendering;

namespace MiniPandoras.World
{
    /// <summary>
    /// 면마다 제 방향대로 해·하늘빛·반사빛·등불을 받는 빛 계산(셰이더 Sprite Lit 3D의 _FORM_LIGHT, 2026-12-27).
    /// 맵의 하늘(<see cref="SkyMood.FormLight"/>)이 켜고, 필드 밖의 무대는 서 있는 동안 끈다.
    /// </summary>
    public static class FormLight
    {
        // 동적 분기 키워드라 켜고 꺼도 셰이더 변형이 늘지 않는다.
        private static readonly GlobalKeyword On = GlobalKeyword.Create("_FORM_LIGHT");

        public static bool Enabled
        {
            get => Shader.IsKeywordEnabled(On);
            set => Shader.SetKeyword(On, value);
        }
    }
}
