using System;
using System.Collections.Generic;
using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// 맵 프리팹 하나의 뿌리. 웹게임 맵에서 들여온 이름 있는 지점(marks), 크기, 분위기(밤빛·날씨·배경)를 가진다.
    /// 바닥 그림·소품·세운 것·충돌·포탈·빛은 자식에 있다(에디터의 MapImporter가 만든다).
    /// </summary>
    public sealed class GameMap : MonoBehaviour
    {
        /// <summary>높이 자료의 촘촘함: 한 칸을 가로세로 이만큼 나눈다(충돌 칸과 같다).</summary>
        public const int HeightsPerTile = 4;

        /// <summary>높이 자료의 1이 몇 칸인지의 역수.</summary>
        public const float HeightUnitsPerTile = 64f;

        // 이웃한 자료가 이보다 크게 다르면 비탈이 아니라 벼랑이다(칸). 벼랑은 섞지 않아, 가장자리에 선 인물이 허공에 묻히지 않는다.
        private const float CliffStep = 0.6f;
        private const float OpenMargin = 10f;

        [SerializeField] private string id;
        [SerializeField] private string displayName;
        [SerializeField] private Vector2Int sizeInTiles;
        [SerializeField] private List<MapPoint> points = new List<MapPoint>();
        [Tooltip("밤·실내의 어두운 빛(웹게임 ambient). 알파가 덮는 정도이고, 0이면 낮이다")]
        [SerializeField] private Color ambient = Color.clear;
        [SerializeField] private MapBackground background;
        [SerializeField] private MapWeather weather;
        [Tooltip("지붕·천장 아래(방·동굴·탑 안). 해를 머리 위 앞쪽에서 비춘다(AmbientLight)")]
        [SerializeField] private bool indoors;
        [Tooltip("둘레까지 풍경을 그린 맵인지(카메라가 맵 밖도 비춘다)")]
        [SerializeField] private bool openAround;
        [Tooltip("횃불·등불 같은 빛. 어두운 맵에서만 켠다")]
        [SerializeField] private Light[] lights = Array.Empty<Light>();
        [Tooltip("물 칸. 날아가는 판도라는 막힌 칸이어도 물 위로는 지나간다")]
        [SerializeField] private Vector2Int[] waterCells = Array.Empty<Vector2Int>();
        [Tooltip("이야기에 따라 바뀌는 모습(낡은 아지트 ↔ 회상 속 전성기의 아지트). 처음 것이 기본 모습이다")]
        [SerializeField] private MapLook[] looks = Array.Empty<MapLook>();
        [Tooltip("위에서 본 맵 그림(에디터의 MinimapBaker가 굽는다). 모습이 있는 맵은 모습마다 그림이 있다")]
        [SerializeField] private Texture2D minimap;
        // 땅 높이. 북쪽 줄부터 서쪽에서 동쪽으로, 자료 하나가 두 바이트(작은 쪽 먼저)다. 비어 있으면 평평한 맵이다.
        [SerializeField, HideInInspector] private byte[] groundHeights = Array.Empty<byte>();

        private HashSet<Vector2Int> water;
        private Portal[] portals;
        private int shownLook;
        private float tallestGround = -1f;

        public string Id => id;
        public string DisplayName => displayName;
        public Color Ambient => ambient;
        public MapBackground Background => background;
        public MapWeather Weather => weather;
        public bool Indoors => indoors;
        public IReadOnlyList<Light> Lights => lights;

        /// <summary>지금 보이는 모습 이름. 모습이 없는 맵은 빈 문자열이다.</summary>
        public string ShownLook { get; private set; } = string.Empty;

        public Vector2Int SizeInTiles => sizeInTiles;

        /// <summary>미니맵에 보일 위에서 본 맵 그림. 맵 사각형(<see cref="Bounds"/>)을 그대로 덮는다. 모습이 있는 맵은 지금 모습의 그림이다.</summary>
        public Texture2D Minimap => looks.Length > 0 ? looks[shownLook].Minimap : minimap;

        /// <summary>
        /// 카메라가 비출 수 있는 곳. 둘레까지 풍경을 그린 맵(아래로 땅이 내려다보이는 뱀성 꼭대기·고목 꼭대기)은 맵 밖도 얼마쯤 비춘다.
        /// </summary>
        public Rect ViewBounds
        {
            get
            {
                Rect bounds = Bounds;
                float margin = openAround ? OpenMargin : 0f;
                return new Rect(bounds.x - margin, bounds.y - margin, bounds.width + margin * 2f, bounds.height + margin * 2f);
            }
        }

        /// <summary>땅에 높낮이가 있는 맵인지.</summary>
        public bool HasHeights => groundHeights.Length > 0;

        /// <summary>가장 높은 땅의 높이(칸).</summary>
        public float TallestGround
        {
            get
            {
                if (tallestGround < 0f)
                {
                    tallestGround = 0f;
                    for (int i = 0; i < groundHeights.Length / 2; i++)
                    {
                        tallestGround = Mathf.Max(tallestGround, StoredHeight(i));
                    }
                }

                return tallestGround;
            }
        }

        /// <summary>맵이 덮는 월드 사각형.</summary>
        public Rect Bounds
        {
            get
            {
                Vector2 topLeft = transform.position;
                return new Rect(topLeft.x, topLeft.y - sizeInTiles.y, sizeInTiles.x, sizeInTiles.y);
            }
        }

        /// <summary>이 맵의 포탈. 맵 안의 포탈은 바뀌지 않으므로 처음 물을 때 한 번만 모은다.</summary>
        public Portal[] Portals => portals ??= GetComponentsInChildren<Portal>(true);

        /// <summary>그 지점의 첫 칸에 선 인물의 발 위치.</summary>
        public bool TryGetPoint(string pointName, out Vector2 position)
        {
            if (TryGetPointCells(pointName, out Vector2Int[] cells))
            {
                position = (Vector2)transform.position + MapCoordinates.CellFoot(cells[0]);
                return true;
            }

            position = default;
            return false;
        }

        /// <summary>그 지점의 칸들(웹게임 칸 좌표). 같은 이름이 여러 칸에 있을 수 있다.</summary>
        public bool TryGetPointCells(string pointName, out Vector2Int[] cells)
        {
            foreach (MapPoint point in points)
            {
                if (point.Name == pointName && point.Cells.Length > 0)
                {
                    cells = point.Cells;
                    return true;
                }
            }

            cells = Array.Empty<Vector2Int>();
            return false;
        }

        /// <summary>그 칸에 붙은 지점 이름(웹게임 pointName). 없으면 null.</summary>
        public string PointAt(Vector2Int cell)
        {
            foreach (MapPoint point in points)
            {
                if (Array.IndexOf(point.Cells, cell) >= 0)
                {
                    return point.Name;
                }
            }

            return null;
        }

        /// <summary>맵 들여오기가 부른다. 자료의 형식은 groundHeights의 설명과 같다.</summary>
        public void SetHeights(byte[] heights)
        {
            groundHeights = heights;
        }

        /// <summary>그 자리(월드 XY) 땅의 높이(칸). 비탈과 계단에서는 이어지고 벼랑에서는 끊긴다. 맵 밖은 가장자리와 같다.</summary>
        public float HeightAt(Vector2 position)
        {
            if (!HasHeights)
            {
                return 0f;
            }

            Vector2 topLeft = transform.position;
            float x = (position.x - topLeft.x) * HeightsPerTile - 0.5f;
            float row = (topLeft.y - position.y) * HeightsPerTile - 0.5f;
            int left = Mathf.FloorToInt(x);
            int top = Mathf.FloorToInt(row);
            float across = x - left;
            float down = row - top;
            float own = HeightOfPart(Mathf.RoundToInt(x), Mathf.RoundToInt(row));
            float north = Mathf.Lerp(Near(left, top, own), Near(left + 1, top, own), across);
            float south = Mathf.Lerp(Near(left, top + 1, own), Near(left + 1, top + 1, own), across);
            return Mathf.Lerp(north, south, down);
        }

        public bool IsWater(Vector2Int cell)
        {
            return water.Contains(cell);
        }

        // 날아가는 탄이 매 프레임 묻는 목록이라 싸우는 도중에 만들지 않도록 맵이 열릴 때 만들어 둔다.
        private void Awake()
        {
            water = new HashSet<Vector2Int>(waterCells);
        }

        private void OnEnable()
        {
            Ground.Use(this);
        }

        private void OnDisable()
        {
            Ground.Forget(this);
        }

        private float Near(int column, int row, float own)
        {
            float height = HeightOfPart(column, row);
            return Mathf.Abs(height - own) > CliffStep ? own : height;
        }

        private float HeightOfPart(int column, int row)
        {
            int width = sizeInTiles.x * HeightsPerTile;
            column = Mathf.Clamp(column, 0, width - 1);
            row = Mathf.Clamp(row, 0, sizeInTiles.y * HeightsPerTile - 1);
            return StoredHeight(row * width + column);
        }

        private float StoredHeight(int index)
        {
            return (groundHeights[index * 2] + groundHeights[index * 2 + 1] * 256) / HeightUnitsPerTile;
        }

        /// <summary>그 이름의 모습 하나만 켠다. 이름이 null이거나 없는 모습이면 기본(처음) 모습이다. 모습이 없는 맵은 그대로다.</summary>
        public void ShowLook(string lookName)
        {
            shownLook = Math.Max(0, Array.FindIndex(looks, look => look.Name == lookName));

            for (int i = 0; i < looks.Length; i++)
            {
                looks[i].Root.SetActive(i == shownLook);
            }

            ShownLook = looks.Length > 0 ? looks[shownLook].Name : string.Empty;
        }
    }

    /// <summary>맵 밖(맵이 화면보다 작을 때 보이는 곳)에 그리는 배경(웹게임 MapDef.background).</summary>
    public enum MapBackground
    {
        Black,
        Void,
        Dusk,
    }

    public enum MapWeather
    {
        None,
        Rain,
        Motes,
    }

    /// <summary>웹게임 맵의 이름 있는 지점. 같은 이름이 여러 칸에 있을 수 있다(넓은 출구 등).</summary>
    [Serializable]
    public struct MapPoint
    {
        [SerializeField] private string name;
        [SerializeField] private Vector2Int[] cells;

        public MapPoint(string name, Vector2Int[] cells)
        {
            this.name = name;
            this.cells = cells;
        }

        public string Name => name;
        public Vector2Int[] Cells => cells ?? Array.Empty<Vector2Int>();
    }

    /// <summary>맵 모습 하나: 그 모습일 때만 있는 집·소품·충돌·빛을 묶은 자식.</summary>
    [Serializable]
    public struct MapLook
    {
        [SerializeField] private string name;
        [SerializeField] private GameObject root;
        [Tooltip("이 모습일 때 위에서 본 맵 그림")]
        [SerializeField] private Texture2D minimap;

        public string Name => name;
        public GameObject Root => root;
        public Texture2D Minimap => minimap;
    }
}
