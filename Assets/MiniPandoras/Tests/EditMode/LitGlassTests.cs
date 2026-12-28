using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace MiniPandoras.Tests
{
    /// <summary>불 켜진 창의 가림 그림(models_glow.png)이 그 맵의 모형 재질에 물려 있는지 본다. 빠지면 오류 없이 창만 벽과 함께 어두워진다.</summary>
    public sealed class LitGlassTests
    {
        private const string MapFolder = "Assets/MiniPandoras/Art/PixelGen/Maps";

        [Test]
        public void EveryGlowPictureIsOnItsModelMaterial()
        {
            string[] pictures = Directory.GetFiles(MapFolder, "models_glow.png", SearchOption.AllDirectories);
            Assert.That(pictures, Is.Not.Empty);
            foreach (string file in pictures)
            {
                string path = file.Replace('\\', '/');
                string map = Path.GetFileName(Path.GetDirectoryName(path));
                var material = AssetDatabase.LoadAssetAtPath<Material>($"Assets/MiniPandoras/Art/Models/{map}.mat");
                Assert.That(material, Is.Not.Null, map);
                Texture glow = material.GetTexture("_GlowMap");
                Assert.That(AssetDatabase.GetAssetPath(glow), Is.EqualTo(path), map);
                Assert.That(new Vector2(glow.width, glow.height) * 2, Is.EqualTo(new Vector2(material.mainTexture.width, material.mainTexture.height)),
                    $"{map}: 가림 그림은 점 하나가 1px, 색 그림은 2px이다");
            }
        }
    }
}
