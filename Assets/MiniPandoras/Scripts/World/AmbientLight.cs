using System.Collections.Generic;
using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// 필드의 해와 하늘빛·안개, 그리고 밤·실내의 어두운 빛(웹게임 FieldScene.renderLighting).
    /// 웹게임은 화면에 어두운 색을 반투명하게 덮고 횃불 자리만 둥글게 도려낸다. HD-2D 필드에서는 해(방향 빛)와 하늘빛(주변광)을
    /// 같은 만큼 어둡게 물들이고, 맵의 점 빛이 횃불 둘레를 밝힌다. 낮(덮는 정도 0)에는 점 빛을 끈다.
    /// 바깥 맵은 저마다 다른 하늘(<see cref="SkyMoods"/>: 해의 자리와 빛깔, 땅을 지나가는 구름 그늘)을 쓴다. 낮은 그늘이 짙다. 밤에 그 빛을 그대로 어둡게 하면 그늘이 새까맣게 묻히므로, 어두울수록 하늘빛이 밝은 밤 빛(<see cref="night"/>)을 섞는다.
    /// 이야기가 장면 도중에 빛을 더할 수 있다(웹게임 extraLights). 맵을 바꾸면 그 맵의 빛만 남는다.
    /// </summary>
    public sealed class AmbientLight : MonoBehaviour
    {
        /// <summary>웹게임 빛 둘레는 빛 색으로 22%쯤 물든다. 점 빛 색은 흰빛에 이만큼 섞는다(맵 들여오기도 같은 값을 쓴다).</summary>
        public const float LightColorShare = 0.35f;

        /// <summary>점 빛을 땅에서 이만큼(칸) 띄운다. 횃불·등불은 사람 키쯤에 걸려 있다.</summary>
        public const float LightHeight = 1.5f;

        // 이만큼 덮으면 온전한 밤 빛이다(밤 맵의 덮는 정도).
        private const float FullNight = 0.5f;

        // 카메라가 보는 땅이 이 높이(칸)를 넘으면 먼 땅이 안개에 잠기기 시작해, 다음 높이에서 온전히 잠긴다. 걸어 다니는 가장 높은 땅(성벽 위 6칸)보다 높다.
        private const float HazeFrom = 7f;
        private const float HazeFull = 15f;

        // 실내(방·동굴·탑 안)의 빛이 오는 쪽: 카메라 쪽 높은 곳. 바깥 해처럼 옆에서 비추면 벽이 방바닥을 가로지르는 긴 그림자를 드리운다.
        // 이 방향이면 그림자는 물건 뒤(북쪽)에 짧게 지고, 북쪽 벽면은 밝다.
        private static readonly Vector3 IndoorLightDirection = new Vector3(-0.25f, 0.45f, 0.86f);

        private static readonly int BounceId = Shader.PropertyToID("_FormBounce");
        private static readonly int LampId = Shader.PropertyToID("_FormLamp");
        private static readonly int ShadeId = Shader.PropertyToID("_SkyShade");
        private static readonly int ShadeMapId = Shader.PropertyToID("_SkyShadeMap");

        [Tooltip("해. 자리와 빛깔은 맵의 하늘이 정한다")]
        [SerializeField] private Light sun;
        [Tooltip("맵마다의 하늘. 낮(덮는 정도 0)의 빛이다")]
        [SerializeField] private SkyMoods skies;
        [Tooltip("온전한 밤의 빛. 밤빛으로 어둡게 물들이기 전의 값이다")]
        [SerializeField] private SkyLook night = new SkyLook { SunIntensity = 1.5f, SunColor = new Color(1f, 0.95f, 0.84f), Sky = new Color(0.66f, 0.72f, 0.82f), FogDensity = 0.011f };
        [Tooltip("어둠이 가장 짙을 때 점 빛 가운데의 세기")]
        [SerializeField] private float pointLightIntensity = 2.2f;

        [Tooltip("탑 꼭대기처럼 높은 데를 비출 때를 아는 카메라")]
        [SerializeField] private FollowCamera follow;
        [Tooltip("높은 데서 내려다볼 때의 안개 짙기. 가까운 탑은 또렷하고 맵이 끝나는 먼 땅은 잠길 만큼")]
        [SerializeField] private float highFogDensity = 0.016f;

        private readonly List<Light> lights = new List<Light>();
        private Camera view;
        private Color background;
        private float fogDensity;

        /// <summary>지금 맵의 하늘(실내면 실내 빛).</summary>
        public SkyMood Mood { get; private set; }

        /// <summary>해 쪽을 바라보는 방향(바깥 맵).</summary>
        public Vector3 TowardSun => -sun.transform.forward;

        private void Awake()
        {
            Mood = skies.For(null);
            view = follow.GetComponent<Camera>();
            background = view.backgroundColor;
        }

        private void LateUpdate()
        {
            // 그늘은 밤이 짙어질수록 걷힌다. 달빛에 구름 그늘까지 지면 밤 맵이 새까매진다.
            float depth = Mood.ShadeDepth * (1f - Mathf.Clamp01(Ambient.a / FullNight));
            Vector2 offset = Mood.ShadeOffset(Time.time) / Mood.ShadeSize;
            Shader.SetGlobalVector(ShadeId, new Vector4(Mathf.Repeat(offset.x, 1f), Mathf.Repeat(offset.y, 1f), 1f / Mood.ShadeSize, depth));
            SinkFarGround(Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(HazeFrom, HazeFull, follow.FocusGround)));
        }

        /// <summary>높은 데를 비추면 맵 밖까지 멀리 보인다. 빈 배경이 검게 드러나지 않게 먼 땅과 배경을 안개 빛으로 잇는다.</summary>
        private void SinkFarGround(float amount)
        {
            RenderSettings.fogDensity = Mathf.Lerp(fogDensity, Mathf.Max(fogDensity, highFogDensity), amount);
            view.backgroundColor = Color.Lerp(background, RenderSettings.fogColor, amount);
        }

        private void OnDisable()
        {
            Shader.SetGlobalVector(ShadeId, Vector4.zero);
            FormLight.Enabled = false;
        }

        /// <summary>지금 덮고 있는 색. 알파가 덮는 정도다.</summary>
        public Color Ambient { get; private set; }

        public void Use(GameMap map)
        {
            lights.Clear();
            lights.AddRange(map.Lights);
            Mood = map.Indoors ? skies.Indoors : skies.For(map.Id);
            sun.transform.rotation = Quaternion.LookRotation(map.Indoors ? IndoorLightDirection : -Mood.TowardSun, Upright.Up);
            Shader.SetGlobalTexture(ShadeMapId, Mood.Shade);
            FormLight.Enabled = Mood.FormLight;
            Set(map.Ambient);
        }

        /// <summary>이야기가 장면 도중에 밤이나 비를 부를 때(웹게임 startRain, field.ambient = …) 쓴다.</summary>
        public void Set(Color ambient)
        {
            Ambient = ambient;
            Color tint = Color.Lerp(Color.white, new Color(ambient.r, ambient.g, ambient.b), ambient.a);
            // 웹게임은 화면(감마) 위에 덮으므로, 빛 세기로 같은 만큼 어둡게 하려면 선형 값으로 바꾼다.
            float brightness = Linear(tint.maxColorComponent);
            Color hue = tint / tint.maxColorComponent;
            hue.a = 1f;
            SkyLook look = SkyLook.Lerp(Mood.Day, night, ambient.a / FullNight);
            sun.intensity = look.SunIntensity * brightness;
            sun.color = look.SunColor * hue;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = look.Sky * hue * brightness;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            fogDensity = look.FogDensity;
            RenderSettings.fogDensity = fogDensity;
            RenderSettings.fogColor = Mood.Haze * hue * brightness;
            Color bounce = sun.color.linear * (sun.intensity * Mood.Bounce);
            Shader.SetGlobalVector(BounceId, new Vector4(bounce.r, bounce.g, bounce.b, Mood.SideSky));
            Color lamp = Mood.LampTint.linear;
            Shader.SetGlobalVector(LampId, new Vector4(lamp.r, lamp.g, lamp.b, Mathf.Clamp01(ambient.a / FullNight)));
            foreach (Light light in lights)
            {
                Apply(light);
            }
        }

        /// <summary>
        /// 그 맵 위 자리에 빛을 하나 더 켠다(웹게임 extraLights, 반지름은 논리 px). 맵을 바꾸면 맵과 함께 사라진다.
        /// </summary>
        public void AddLight(Transform map, Vector2 position, float radiusPixels, Color color)
        {
            var light = new GameObject("Story Light").AddComponent<Light>();
            light.transform.SetParent(map, false);
            light.transform.position = (Vector3)position + Upright.Up * LightHeight + Ground.LiftAt(position);
            light.type = LightType.Point;
            light.color = Color.Lerp(Color.white, color, LightColorShare);
            light.range = MapCoordinates.Pixels(radiusPixels);
            light.shadows = LightShadows.None;
            lights.Add(light);
            Apply(light);
        }

        /// <summary>점 빛은 어두운 만큼 세게 켠다(웹게임은 빛 자리의 어둠을 모두 도려낸다). 낮에는 하늘이 정한 만큼만 켜서 그늘을 밝힌다(대개 끈다).</summary>
        private void Apply(Light light)
        {
            if (light == null)
            {
                return;
            }

            float strength = Mathf.Max(Ambient.a, Mood.LampsByDay);
            light.enabled = strength > 0f;
            light.intensity = pointLightIntensity * strength;
        }

        private static float Linear(float brightness)
        {
            return QualitySettings.activeColorSpace == ColorSpace.Linear ? Mathf.GammaToLinearSpace(brightness) : brightness;
        }
    }
}
