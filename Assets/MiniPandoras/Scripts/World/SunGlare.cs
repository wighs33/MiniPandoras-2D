using System.Collections.Generic;
using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// HD-2D 필드의 햇살: 화면 구석에서 흘러드는 해의 눈부심(2026-12-27 사용자가 보여 준 그림). 별처럼 뻗는 빛살, 해를 두르는 옅은 고리,
    /// 해에서 화면 가운데를 지나는 줄 위에 맺히는 무지갯빛 점들이다. 해는 하늘(<see cref="SkyMood.TowardSun"/>)이 정한 쪽 위 모서리의 바로 바깥에 있다.
    /// 하얀 해가 화면 안에 보이거나 빠르게 깜빡이면 눈이 부신 사람이 있어서(같은 날 지적), 해는 밖에 두고 옅고 느리게 일렁인다.
    /// 주인공이 걸으면 해가 조금씩 움직여 점들이 반대로 미끄러지고, 숲에서는 나뭇잎에 가렸다 드러나듯 옅어졌다 짙어진다.
    /// 전에는 비스듬한 빛 띠(줄무늬가 거슬린다), 그다음에는 땅의 볕 자리와 빛기둥(무대조명 같다)이었고 둘 다 걷어 냈다.
    /// 밤·비·실내·차원공간에서는 사라진다.
    /// </summary>
    public sealed class SunGlare : MonoBehaviour
    {
        // 밤빛이 이만큼 넘게 덮으면(밤·비) 햇살이 없다.
        private const float DarkestAmbient = 0.25f;
        // 한 맵 안에서 낮밤이 바뀔 때 햇살이 차오르고 걷히는 빠르기(1초에)
        private const float DaylightPerSecond = 0.8f;
        // 해가 있는 자리(화면 가운데가 0, 끝이 1). 모서리의 바로 바깥이라 하얀 해는 보이지 않는다.
        private static readonly Vector2 SunCorner = new Vector2(0.95f, 1.08f);
        // 걸을 때 해가 화면에서 움직이는 폭과, 한 번 오가는 데 걷는 거리(칸)
        private static readonly Vector2 SunRoam = new Vector2(0.05f, 0.03f);
        private static readonly Vector2 RoamTiles = new Vector2(70f, 55f);
        // 빛 알갱이가 떠오르는 자리: 주인공 둘레까지.
        private static readonly Vector2 MoteArea = new Vector2(20f, 12f);

        private static readonly int SunId = Shader.PropertyToID("_Sun");
        private static readonly int TintId = Shader.PropertyToID("_Tint");

        // 그림 한 장(sun_glare.png)에서 조각마다의 자리. Tools/PixelGen/sun_glare.py의 칸과 같다.
        private static readonly Rect Star = new Rect(0f, 0f, 0.5f, 1f);
        private static readonly Rect Ring = new Rect(0.5f, 0.5f, 0.25f, 0.5f);
        private static readonly Rect Rainbow = new Rect(0.75f, 0.5f, 0.25f, 0.5f);
        private static readonly Rect Spark = new Rect(0.5f, 0f, 0.125f, 0.25f);
        private static readonly Rect Ember = new Rect(0.625f, 0f, 0.125f, 0.25f);
        private static readonly Rect Veil = new Rect(0.75f, 0f, 0.25f, 0.5f);

        // 눈부심을 이루는 조각들. 자리는 해가 0, 화면 가운데가 0.5, 해의 맞은편이 1이다. 크기는 화면 세로의 절반을 1로 잰 반지름이다.
        // 주인공이 서는 가운데(0.4~0.6)에는 아무것도 두지 않는다.
        private static readonly Piece[] Pieces =
        {
            new Piece(Star, 0f, 1.6f, 0.72f, 0.05f),
            new Piece(Star, 0f, 1.15f, 0.3f, -0.09f),
            new Piece(Ring, 0f, 0.95f, 0.42f, 0f),
            new Piece(Spark, 0.185f, 0.08f, 0.5f, 0f),
            new Piece(Rainbow, 0.24f, 0.16f, 0.5f, 0f),
            new Piece(Veil, 0.31f, 0.2f, 0.1f, 0f),
            new Piece(Ember, 0.65f, 0.1f, 0.2f, 0f),
            new Piece(Rainbow, 0.73f, 0.18f, 0.24f, 0f),
            new Piece(Veil, 0.84f, 0.32f, 0.08f, 0f),
        };

        [SerializeField] private FollowCamera view;
        [SerializeField] private AmbientLight ambient;
        [Tooltip("눈부심 재질(MiniPandoras/Sun Glare)")]
        [SerializeField] private Material glareMaterial;
        [Tooltip("빛처럼 더해 그리는 재질(MiniPandoras/Sprite Additive). 빛 알갱이가 부드러운 빛 그림을 입혀 쓴다")]
        [SerializeField] private Material additive;

        private MeshRenderer glare;
        private Mesh mesh;
        private Material moteMaterial;
        private MaterialPropertyBlock block;
        private ParticleSystem motes;
        private bool outdoors;
        private float daylight;

        private bool Sunny => outdoors && ambient.Ambient.a <= DarkestAmbient && ambient.Mood.Glare > 0f;

        /// <summary>
        /// 맵을 열 때 맵 이동이 밤빛을 바꾼 뒤에 부른다. 건물 안이면 바로 끈다
        /// (천천히 걷히면 안으로 들어온 뒤에도 얼마 동안 햇살과 빛 알갱이가 보인다).
        /// </summary>
        public void Use(GameMap map)
        {
            // 차원공간은 실내가 아니지만 해가 없다.
            outdoors = !map.Indoors && map.Background != MapBackground.Void;
            daylight = Sunny ? 1f : 0f;
            EmitMotesByDay();
            motes.Clear();
        }

        private void Awake()
        {
            block = new MaterialPropertyBlock();
            mesh = Build();
            var go = new GameObject("Glare");
            go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            glare = go.AddComponent<MeshRenderer>();
            glare.sharedMaterial = glareMaterial;
            glare.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            glare.receiveShadows = false;
            glare.enabled = false;
            motes = Motes();
        }

        private void OnDestroy()
        {
            Destroy(mesh);
            Destroy(moteMaterial);
        }

        private void LateUpdate()
        {
            daylight = Mathf.MoveTowards(daylight, Sunny ? 1f : 0f, DaylightPerSecond * Time.deltaTime);
            Vector2 focus = view.Focus;
            SkyMood mood = ambient.Mood;
            // 나뭇잎이나 엷은 구름이 해를 가렸다 비켜난다. 달려도 한 번 바뀌는 데 2초가 넘게 걸리도록 느리게 둔다.
            float open = Mathf.PerlinNoise(focus.x * 0.07f + Time.time * 0.1f, focus.y * 0.07f + Time.time * 0.04f);
            float strength = mood.Glare * daylight * Mathf.Lerp(1f, Mathf.SmoothStep(0f, 1f, open * 1.4f), mood.Flicker);
            glare.enabled = strength > 0.001f;
            if (glare.enabled)
            {
                // 화면에 붙어 그려지므로 자리는 화면 밖이라 빠지지 않게만 맞춘다.
                glare.transform.position = (Vector3)focus + Upright.Up * view.FocusGround;
                Vector2 roam = new Vector2(Mathf.Sin(focus.x * 2f * Mathf.PI / RoamTiles.x), Mathf.Sin(focus.y * 2f * Mathf.PI / RoamTiles.y));
                var sun = new Vector2(Mathf.Sign(mood.TowardSun.x) * SunCorner.x, SunCorner.y) + Vector2.Scale(roam, SunRoam);
                block.SetVector(SunId, sun);
                block.SetColor(TintId, Color.Lerp(Color.white, mood.Day.SunColor, 0.6f) * strength);
                glare.SetPropertyBlock(block);
            }

            motes.transform.position = new Vector3(focus.x, focus.y + MoteArea.y / 4f, 0f) + Upright.Up * 1.5f + Ground.LiftAt(focus);
            EmitMotesByDay();
        }

        private void EmitMotesByDay()
        {
            ParticleSystem.EmissionModule emission = motes.emission;
            emission.enabled = daylight > 0.01f;
            emission.rateOverTime = ambient.Mood.Motes;
        }

        /// <summary>조각마다 네모 하나. 꼭짓점 자리는 네모의 모서리(±1)일 뿐이고, 화면의 자리는 셰이더가 해의 자리로 잡는다.</summary>
        private static Mesh Build()
        {
            var corners = new List<Vector3>();
            var uv = new List<Vector2>();
            var placing = new List<Vector4>();
            var triangles = new List<int>();
            foreach (Piece piece in Pieces)
            {
                int first = corners.Count;
                for (int corner = 0; corner < 4; corner++)
                {
                    float x = corner % 2;
                    float y = corner / 2;
                    corners.Add(new Vector3(x * 2f - 1f, y * 2f - 1f, 0f));
                    uv.Add(new Vector2(piece.Image.x + piece.Image.width * x, piece.Image.y + piece.Image.height * y));
                    placing.Add(new Vector4(piece.Along, piece.Size, piece.Strength, piece.Sway));
                }

                triangles.AddRange(new[] { first, first + 2, first + 1, first + 2, first + 3, first + 1 });
            }

            var mesh = new Mesh { name = "Sun Glare" };
            mesh.SetVertices(corners);
            mesh.SetUVs(0, uv);
            mesh.SetUVs(1, placing);
            mesh.SetTriangles(triangles, 0);
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 10f);
            return mesh;
        }

        /// <summary>햇살 속을 천천히 떠오르며 반짝였다 사라지는 빛 알갱이.</summary>
        private ParticleSystem Motes()
        {
            var go = new GameObject("Motes");
            go.transform.SetParent(transform, false);
            go.transform.rotation = Quaternion.identity;
            var particles = go.AddComponent<ParticleSystem>();
            particles.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

            ParticleSystem.MainModule main = particles.main;
            main.loop = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(4f, 7f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.08f, 0.16f);
            main.startColor = new Color(1f, 0.94f, 0.75f, 1f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 90;

            ParticleSystem.ShapeModule shape = particles.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(MoteArea.x, MoteArea.y, 2.5f);

            ParticleSystem.VelocityOverLifetimeModule velocity = particles.velocityOverLifetime;
            velocity.enabled = true;
            velocity.space = ParticleSystemSimulationSpace.World;
            velocity.x = new ParticleSystem.MinMaxCurve(-0.08f, 0.08f);
            velocity.y = new ParticleSystem.MinMaxCurve(-0.05f, 0.05f);
            // 높이는 -Z 쪽이라 천천히 떠오른다.
            velocity.z = new ParticleSystem.MinMaxCurve(-0.15f, -0.05f);

            ParticleSystem.ColorOverLifetimeModule color = particles.colorOverLifetime;
            color.enabled = true;
            var fade = new Gradient();
            fade.SetKeys(
                new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.3f), new GradientAlphaKey(1f, 0.7f), new GradientAlphaKey(0f, 1f) });
            color.color = fade;

            var renderer = go.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            moteMaterial = new Material(additive) { mainTexture = EffectSprites.Glow.texture };
            renderer.sharedMaterial = moteMaterial;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            particles.Play();
            return particles;
        }

        /// <summary>눈부심의 조각 하나.</summary>
        private readonly struct Piece
        {
            public Piece(Rect image, float along, float size, float strength, float sway)
            {
                Image = image;
                Along = along;
                Size = size;
                Strength = strength;
                Sway = sway;
            }

            public Rect Image { get; }
            public float Along { get; }
            public float Size { get; }
            public float Strength { get; }

            /// <summary>천천히 좌우로 도는 폭(라디안). 해의 빛살 두 겹이 엇갈려 돌아 반짝인다.</summary>
            public float Sway { get; }
        }
    }
}
