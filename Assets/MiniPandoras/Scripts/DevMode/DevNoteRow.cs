using System;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace MiniPandoras.DevMode
{
    /// <summary>개발자 모드 목록의 한 줄: 종류, 시점, 쓴 글. 끝난 기록은 흐리다.</summary>
    public sealed class DevNoteRow : MonoBehaviour
    {
        private const float DoneAlpha = 0.5f;

        [SerializeField] private Button button;
        [SerializeField] private CanvasGroup group;
        [SerializeField] private TMP_Text kind;
        [SerializeField] private TMP_Text place;
        [SerializeField] private TMP_Text text;

        public event Action Pressed;

        public void Show(string kind, string place, string text, bool done)
        {
            this.kind.text = kind;
            this.place.text = place;
            this.text.text = text;
            group.alpha = done ? DoneAlpha : 1f;
        }

        private void Awake()
        {
            button.onClick.AddListener(() => Pressed?.Invoke());
        }
    }
}
