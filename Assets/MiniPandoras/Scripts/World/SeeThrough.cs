using UnityEngine;

namespace MiniPandoras.World
{
    /// <summary>
    /// 인물을 가린 것이 비쳤다가 되돌아오는 정도. 가리는 동안 <see cref="MakeWay"/>를 계속 부르면 옅어지고, 부르지 않으면 되돌아온다.
    /// 나무·집은 <see cref="Occluder"/>가, 싸우는 적은 Characters.CharacterBody가 쓴다.
    /// </summary>
    public sealed class SeeThrough
    {
        private const float FadePerSecond = 4f;
        // 가렸다 말았다 할 때 깜빡이지 않게, 더 가리지 않아도 잠깐은 비친 채 둔다.
        private const float LingerSeconds = 0.25f;

        private readonly float faintest;
        private float lastHiding = float.NegativeInfinity;

        /// <param name="faintest">가장 옅을 때의 알파. 셰이더가 4×4 격자에서 이만큼만 남긴다(0.25면 네 점, 0.375면 여섯 점).</param>
        public SeeThrough(float faintest)
        {
            this.faintest = faintest;
        }

        /// <summary>지금 보이는 정도(1이면 그대로, 작을수록 비친다).</summary>
        public float Alpha { get; private set; } = 1f;

        /// <summary>다 되돌아와서 더 바뀔 것이 없는지.</summary>
        public bool IsSettled => Alpha >= 1f && !IsHiding;

        private bool IsHiding => Time.time - lastHiding < LingerSeconds;

        /// <summary>지금 인물을 가리고 있다고 알린다. 가리는 동안 계속 부른다.</summary>
        public void MakeWay()
        {
            lastHiding = Time.time;
        }

        /// <summary>한 프레임만큼 옅어지거나 되돌아온다.</summary>
        public void Step()
        {
            Alpha = Mathf.MoveTowards(Alpha, IsHiding ? faintest : 1f, FadePerSecond * Time.deltaTime);
        }

        /// <summary>가린 적이 없던 때로 바로 되돌린다.</summary>
        public void Clear()
        {
            lastHiding = float.NegativeInfinity;
            Alpha = 1f;
        }
    }
}
