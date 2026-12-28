using UnityEngine;
using UnityEngine.Rendering;

namespace MiniPandoras.World
{
    /// <summary>
    /// 필드 그림의 노멀맵(2026-12-09, 먼저 hillia 한 맵). 맵 들여오기가 노멀맵을 구운 맵의 바닥·소품·모형·나무·잔디에
    /// 노멀맵을 읽는 재질(셰이더 Sprite Lit 3D의 <see cref="MaterialKeyword"/>)을 입힌다. 인물·몬스터는 노멀맵이 없다.
    /// 여기 스위치를 끄면 그 재질도 노멀맵을 읽지 않고 예전 법선 그대로 그린다. 두 화면을 견주거나 휴대폰에서 노멀맵의 값을 잴 때 쓴다.
    /// </summary>
    public static class NormalMaps
    {
        /// <summary>노멀맵을 읽는 재질의 키워드.</summary>
        public const string MaterialKeyword = "_NORMALMAP";

        // 셰이더의 동적 분기 키워드라 켜고 꺼도 변형이 늘지 않는다. 기본(꺼짐)이 노멀맵을 읽는 쪽이다.
        private static readonly GlobalKeyword Off = GlobalKeyword.Create("_NORMAL_MAPS_OFF");

        public static bool Enabled
        {
            get => !Shader.IsKeywordEnabled(Off);
            set => Shader.SetKeyword(Off, !value);
        }

        /// <summary>그 재질이 노멀맵을 읽는지. 읽는 재질로 그리는 메시는 탄젠트가 있어야 한다.</summary>
        public static bool ReadBy(Material material)
        {
            return material != null && material.IsKeywordEnabled(MaterialKeyword);
        }
    }
}
