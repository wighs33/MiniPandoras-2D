using System;
using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// 바깥 맵의 하늘 모음(2026-12-27 사용자 요청 「태양 빛이 단조롭고 거슬린다」). 어느 맵이 어느 하늘을 쓰는지도 여기 적는다.
    /// 전에는 모든 바깥 맵이 같은 해 하나를 썼다. 첫 하늘이 기본이고, 적지 않은 맵은 기본을 쓴다.
    /// </summary>
    [CreateAssetMenu(menuName = "MiniPandoras/Sky Moods")]
    public sealed class SkyMoods : ScriptableObject
    {
        [Tooltip("바깥 맵의 하늘. 첫 하늘이 기본이다")]
        [SerializeField] private SkyMood[] moods = Array.Empty<SkyMood>();
        [Tooltip("실내(방·동굴·탑 안)의 빛. 해의 자리는 AmbientLight가 정하고, 그늘과 눈부심은 쓰지 않는다")]
        [SerializeField] private SkyMood indoors;

        public SkyMood Indoors => indoors;

        public SkyMood For(string mapId)
        {
            foreach (SkyMood mood in moods)
            {
                if (Array.IndexOf(mood.Maps, mapId) >= 0)
                {
                    return mood;
                }
            }

            return moods[0];
        }
    }

    /// <summary>하늘 하나: 해의 자리와 빛, 땅을 지나가는 그늘(구름이나 나뭇잎), 해의 눈부심.</summary>
    [Serializable]
    public sealed class SkyMood
    {
        [SerializeField] private string name;
        [SerializeField] private string[] maps = Array.Empty<string>();

        [Header("해")]
        [Tooltip("땅에서 올려다본 높이(도). 낮을수록 그림자가 길다")]
        [SerializeField, Range(20f, 80f)] private float sunHeight = 40f;
        [Tooltip("해가 있는 쪽(도). 0이 동쪽, 90이 북쪽, 180이 서쪽. 남쪽에 두면 집 앞면의 그늘이 어긋나고, 동쪽에 두면 해의 눈부심이 미니맵에 가린다")]
        [SerializeField, Range(0f, 180f)] private float sunBearing = 30f;
        [SerializeField] private SkyLook day;
        [Tooltip("먼 곳이 엷어지는 안개 빛")]
        [SerializeField] private Color haze = Color.gray;

        [Header("면이 받는 빛")]
        [Tooltip("켜면 벽·지붕이 제 방향대로 해·하늘·반사빛을 받고, 그림자가 도트 단계로 끊긴다. 끄면 모든 면이 땅의 밝기를 빌린다")]
        [SerializeField] private bool formLight;
        [Tooltip("볕 든 땅이 앞에 선 벽에 되비추는 햇빛의 몫")]
        [SerializeField, Range(0f, 1f)] private float bounce = 0.15f;
        [Tooltip("옆을 보는 면에 남는 하늘빛의 몫(아래를 보는 면의 값이고, 벽은 1과의 가운데다)")]
        [SerializeField, Range(0f, 1f)] private float sideSky = 0.5f;
        [Tooltip("낮에도 켜 두는 등불의 세기(온전한 밤을 1로). 볕 든 자리에서는 묻히고 그늘에서 산다")]
        [SerializeField, Range(0f, 1f)] private float lampsByDay;
        [Tooltip("등불에 덧입히는 빛깔. 흰색이면 등불마다 제 빛깔 그대로다")]
        [SerializeField] private Color lampTint = Color.white;

        [Header("땅을 지나가는 그늘")]
        [Tooltip("그늘 모양. 흰 곳이 그늘이고, 가로세로로 이어진다")]
        [SerializeField] private Texture2D shade;
        [Tooltip("그늘에서 줄어드는 햇빛의 몫")]
        [SerializeField, Range(0f, 1f)] private float shadeDepth = 0.5f;
        [Tooltip("그늘 그림 한 장이 덮는 칸")]
        [SerializeField, Min(1f)] private float shadeSize = 40f;
        [Tooltip("흘러가는 빠르기(1초에 몇 칸). 구름")]
        [SerializeField] private Vector2 drift;
        [Tooltip("제자리에서 흔들리는 폭(칸). 나뭇잎")]
        [SerializeField] private float sway;

        [Header("해의 눈부심")]
        [Tooltip("화면 구석에서 흘러드는 해의 빛살·고리·무지갯빛 점의 세기. 0이면 없다")]
        [SerializeField, Range(0f, 1f)] private float glare;
        [Tooltip("나뭇잎이나 구름에 가려 약해지는 몫. 숲에서 크다")]
        [SerializeField, Range(0f, 1f)] private float flicker;
        [Tooltip("1초에 떠오르는 빛 알갱이")]
        [SerializeField, Min(0f)] private float motes;

        public string Name => name;
        public string[] Maps => maps;
        public SkyLook Day => day;
        public Color Haze => haze;
        public bool FormLight => formLight;
        public float Bounce => bounce;
        public float SideSky => sideSky;
        public float LampsByDay => lampsByDay;
        public Color LampTint => lampTint;
        public Texture2D Shade => shade;
        public float ShadeDepth => shadeDepth;
        public float ShadeSize => shadeSize;
        public float Glare => glare;
        public float Flicker => flicker;
        public float Motes => motes;

        /// <summary>땅에서 해를 바라보는 방향.</summary>
        public Vector3 TowardSun
        {
            get
            {
                float height = sunHeight * Mathf.Deg2Rad;
                float bearing = sunBearing * Mathf.Deg2Rad;
                return new Vector3(Mathf.Cos(bearing), Mathf.Sin(bearing), 0f) * Mathf.Cos(height) + Upright.Up * Mathf.Sin(height);
            }
        }

        /// <summary>그 때 그늘 그림이 옮겨 간 만큼(칸).</summary>
        public Vector2 ShadeOffset(float time)
        {
            // 두 박자가 맞물리지 않아 같은 흔들림이 되풀이되어 보이지 않는다.
            var swaying = new Vector2(Mathf.Sin(time * 0.9f) + 0.5f * Mathf.Sin(time * 2.3f), 0.6f * Mathf.Sin(time * 1.3f));
            return drift * time + swaying * sway;
        }
    }

    /// <summary>해·하늘빛·안개 한 벌.</summary>
    [Serializable]
    public struct SkyLook
    {
        [Tooltip("맵 그림은 이미 밝기가 칠해져 있어서, 땅이 받는 햇빛 + 하늘빛이 1쯤이면 그림이 원래 색으로 보인다. 해가 낮을수록 땅은 햇빛을 덜 받는다")]
        public float SunIntensity;
        public Color SunColor;
        [Tooltip("그늘에도 남는 하늘빛")]
        public Color Sky;
        [Tooltip("안개의 짙기. 가까운 어두운 곳까지 밝은 안개색으로 뜨지 않을 만큼만")]
        public float FogDensity;

        public static SkyLook Lerp(SkyLook from, SkyLook to, float amount)
        {
            return new SkyLook
            {
                SunIntensity = Mathf.Lerp(from.SunIntensity, to.SunIntensity, amount),
                SunColor = Color.Lerp(from.SunColor, to.SunColor, amount),
                Sky = Color.Lerp(from.Sky, to.Sky, amount),
                FogDensity = Mathf.Lerp(from.FogDensity, to.FogDensity, amount),
            };
        }
    }
}
