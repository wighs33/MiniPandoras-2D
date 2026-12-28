using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace MiniPandoras.Editor.WebGame
{
    /// <summary>
    /// 맵 하나의 노멀맵(2026-12-09 사용자 요청, 먼저 hillia 한 맵을 휴대폰에서 재 보고 넓힌다).
    /// 맵 폴더에 바닥의 노멀맵(ground_normal.png)이 있으면 Tools/HD2D/normal_maps.py가 그 맵의 그림을 모두 구운 것으로 보고,
    /// 그림 옆에 구운 노멀맵을 붙여 노멀맵을 읽는 재질(셰이더 _NORMALMAP)로 세운다. 없는 맵은 예전 그대로다.
    /// 흙바닥의 높이에서 노멀맵을 낸 맵(Tools/PixelGen/soil.py, map.json의 normalMaps가 "ground")은 그 맵 폴더의 그림(바닥·둘레 받침·가장자리의 흙 조각)만 읽는다.
    /// 여러 맵이 함께 쓰는 나무·소품·잔디 그림에도 구운 노멀맵이 있어서, 가리지 않으면 그것들까지 바뀐다.
    /// 맵 들여오기가 세우는 것(바닥·벽과 절벽을 일으킨 바닥·바닥 장식·소품·세운 그림·모형·나무·잔디·둘레 받침)만 받고, 인물·몬스터는 받지 않는다.
    /// </summary>
    internal sealed class MapNormalMaps
    {
        private const string GroundNormalMap = "ground_normal.png";
        private const string GroundOnly = "ground";

        // 비어 있지 않으면 이 폴더의 그림만 노멀맵을 읽는다.
        private readonly string onlyFolder;

        private MapNormalMaps(bool enabled, string onlyFolder)
        {
            Enabled = enabled;
            this.onlyFolder = onlyFolder;
        }

        internal bool Enabled { get; }

        /// <summary>맵 폴더(Art/PixelGen/Maps/&lt;id&gt;)의 노멀맵.</summary>
        internal static MapNormalMaps Load(string folder, MapData data)
        {
            return new MapNormalMaps(File.Exists($"{folder}/{GroundNormalMap}"), data.normalMaps == GroundOnly ? folder + "/" : null);
        }

        /// <summary>스프라이트: 그림에 노멀맵이 있으면 붙이고, 지금 재질과 같으면서 노멀맵을 읽는 재질로 바꾼다.</summary>
        internal void Apply(SpriteRenderer renderer)
        {
            if (!Reads(renderer.sprite))
            {
                return;
            }

            Sprite sprite = FieldSprites.AttachNormalMap(renderer.sprite);
            if (sprite != null)
            {
                renderer.sprite = sprite;
                renderer.sharedMaterial = FieldSprites.NormalMapped(renderer.sharedMaterial);
            }
        }

        /// <summary>여러 맵이 함께 쓰는 메시 재질(풀·잎): 그 그림의 노멀맵을 읽는 재질. 노멀맵이 없으면 그 재질 그대로다.</summary>
        internal Material Apply(Material shared)
        {
            Texture2D normalMap = NormalMapOf(shared.mainTexture);
            return normalMap != null ? FieldSprites.NormalMapped(shared, normalMap) : shared;
        }

        /// <summary>맵마다 만드는 메시 재질(모형·둘레 받침)이 그 그림의 노멀맵을 읽게 한다. 읽게 했으면 메시에 탄젠트를 넣어야 한다.</summary>
        internal bool ReadInto(Material own)
        {
            Texture2D normalMap = NormalMapOf(own.mainTexture);
            if (normalMap == null)
            {
                return false;
            }

            FieldSprites.ReadNormalMap(own, normalMap);
            return true;
        }

        private Texture2D NormalMapOf(Texture picture)
        {
            if (!Reads(picture))
            {
                return null;
            }

            string normalPath = FieldSprites.NormalMapPath(AssetDatabase.GetAssetPath(picture));
            return normalPath != null ? FieldSprites.ImportNormalMap(normalPath, picture.filterMode) : null;
        }

        private bool Reads(Object picture)
        {
            return Enabled && picture != null && (onlyFolder == null || AssetDatabase.GetAssetPath(picture).StartsWith(onlyFolder, StringComparison.Ordinal));
        }
    }
}
