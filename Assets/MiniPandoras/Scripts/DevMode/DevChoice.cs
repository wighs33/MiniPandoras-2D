using System;
using MiniPandoras.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace MiniPandoras.DevMode
{
    /// <summary>개발자 모드 창에서 여럿 중 하나를 고르는 버튼. 고른 것은 등불 색이다.</summary>
    public sealed class DevChoice : MonoBehaviour
    {
        private static readonly Color Unpicked = new Color32(0x3a, 0x4b, 0x72, 0xff);
        private static readonly Color PickedInk = new Color32(0x08, 0x14, 0x21, 0xff);

        [SerializeField] private Button button;
        [SerializeField] private Image fill;
        [SerializeField] private TMP_Text label;

        public event Action Pressed;

        public string Text
        {
            get => label.text;
            set => label.text = value;
        }

        public void SetPicked(bool picked)
        {
            fill.color = picked ? UiPalette.Gold : Unpicked;
            label.color = picked ? PickedInk : UiPalette.Ink;
        }

        private void Awake()
        {
            button.onClick.AddListener(() => Pressed?.Invoke());
        }
    }
}
