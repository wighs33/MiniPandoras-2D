using System;
using MiniPandoras.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace MiniPandoras.DevMode
{
    /// <summary>개발자 모드의 핀 창: 지금 시점에 메모를 남긴다. 메모를 비워도 시점과 화면 사진은 남는다.</summary>
    public sealed class DevPinWindow : MonoBehaviour
    {
        [SerializeField] private WindowMotion window;
        [SerializeField] private Button closeButton;
        [Tooltip("몇 장, 어느 맵, 어떤 대사 때인지")]
        [SerializeField] private TMP_Text place;
        [SerializeField] private TMP_InputField memo;
        [SerializeField] private Button saveButton;
        [SerializeField] private Button deleteButton;

        public event Action<string> Saved;
        public event Action Deleted;
        public event Action Cancelled;

        public void Show(string place, string memo, bool canDelete)
        {
            this.place.text = place;
            this.memo.text = memo;
            deleteButton.gameObject.SetActive(canDelete);
            window.Open();
            this.memo.ActivateInputField();
            this.memo.MoveTextEnd(false);
        }

        public void Hide()
        {
            window.Close();
        }

        private void Awake()
        {
            closeButton.onClick.AddListener(() => Cancelled?.Invoke());
            saveButton.onClick.AddListener(() => Saved?.Invoke(memo.text));
            deleteButton.onClick.AddListener(() => Deleted?.Invoke());
        }
    }
}
