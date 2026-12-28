using MiniPandoras.Characters;
using UnityEngine;

namespace MiniPandoras.Player
{
    /// <summary>
    /// 조종하는 인물의 머리 위에 떠 있는 역삼각형(사용자 요청 2026-12-28). 모든 인물이 같은 외곽선을 두르므로, 누가 나인지는 이것으로 안다.
    /// 직접 움직일 수 있는 동안만 보인다. 연출과 대화에서는 머리 위에 감정 아이콘이 뜨므로 비켜 준다.
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    public sealed class PlayerMarker : MonoBehaviour
    {
        private const float DotsPerTile = 64f;
        // 머리카락 끝과 세모 끝 사이(점)
        private const float GapDots = 5f;
        // 천천히 오르내리는 높이(점)와 한 번 오르내리는 시간(초). 점 단위로 움직여 도트가 번지지 않는다.
        private const float BobDots = 2f;
        private const float BobSeconds = 1.4f;

        [Tooltip("키를 재는 인물. 회상에서 다른 인물을 조종하면 그 키를 따른다")]
        [SerializeField] private CharacterBody body;

        private SpriteRenderer spriteRenderer;

        public bool IsShown => spriteRenderer.enabled;

        public void Show(bool shown)
        {
            spriteRenderer.enabled = shown;
        }

        private void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            spriteRenderer.enabled = false;
        }

        private void LateUpdate()
        {
            float bob = Mathf.Round((1f + Mathf.Sin(Time.time * 2f * Mathf.PI / BobSeconds)) * 0.5f * BobDots);
            // 지금 그림이 아니라 서 있는 그림으로 잰다. 걸음마다 키가 1~2점씩 달라 표시가 떨린다.
            float head = body.Sheet.Standing.bounds.max.y;
            transform.localPosition = new Vector3(0f, head + (GapDots + bob) / DotsPerTile, 0f);
        }
    }
}
