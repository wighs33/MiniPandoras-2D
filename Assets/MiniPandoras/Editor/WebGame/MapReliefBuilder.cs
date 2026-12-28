using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace MiniPandoras.Editor.WebGame
{
    /// <summary>
    /// 벽·절벽을 그린 맵(relief.png가 있는 맵)의 바닥: 바닥 그림을 높이대로 일으킨 메시(<see cref="ReliefMesh"/>).
    /// 바닥 장식(먼지·양탄자·벽에 건 걸개·판자로 막은 창)은 벽면을 따라 함께 서야 하므로 따로 눕히지 않고 바닥 그림에 겹쳐 굽는다.
    /// 모습(낡은 아지트 ↔ 전성기)마다 장식이 다르면 모습마다 그림을 하나씩 굽고, 메시는 함께 쓴다. 그 바닥은 모습 묶음 아래에 두어 모습과 함께 켜진다.
    /// 노멀맵을 구운 맵(<see cref="MapNormalMaps"/>)이면 바닥의 노멀맵에 장식의 노멀맵을 같은 자리에 겹친 노멀맵도 굽는다.
    /// 그림·메시·재질은 Art/Relief에 둔다.
    /// </summary>
    internal static class MapReliefBuilder
    {
        private const string Folder = "Assets/MiniPandoras/Art/Relief";

        /// <summary>새로 들여오기를 시작할 때 지난번에 구운 것을 지운다.</summary>
        internal static void Reset()
        {
            AssetDatabase.DeleteAsset(Folder);
            EnsureFolder();
        }

        private static void EnsureFolder()
        {
            if (!AssetDatabase.IsValidFolder(Folder))
            {
                AssetDatabase.CreateFolder(Path.GetDirectoryName(Folder).Replace('\\', '/'), Path.GetFileName(Folder));
            }
        }

        /// <param name="looks">모습 이름 → 모습 묶음. 모습이 없는 맵은 비어 있다.</param>
        internal static void AddGround(Transform root, MapData data, MapRelief relief, string groundPath, string decalFolder, Dictionary<string, Transform> looks,
            MapNormalMaps normalMaps)
        {
            EnsureFolder();
            Mesh mesh = AssetFiles.Save(ReliefMesh.Build(relief, PaintedDots(groundPath, relief), "Relief " + data.id, normalMaps.Enabled), $"{Folder}/{data.id}.asset");
            DecalData[] shared = System.Array.FindAll(data.decals, decal => MapImporter.IsShared(decal.look));
            if (looks.Count == 0)
            {
                AddRenderer(root, mesh, Paint(data.id, groundPath, decalFolder, shared, normalMaps));
                return;
            }

            foreach (KeyValuePair<string, Transform> look in looks)
            {
                var decals = new List<DecalData>(shared);
                decals.AddRange(System.Array.FindAll(data.decals, decal => decal.look == look.Key));
                AddRenderer(look.Value, mesh, Paint($"{data.id}_{look.Key}", groundPath, decalFolder, decals.ToArray(), normalMaps));
            }
        }

        /// <summary>높이 지도의 점마다 바닥 그림이 칠해졌는지(그 점을 덮는 그림 px 가운데 하나라도 투명하지 않은지).</summary>
        private static bool[] PaintedDots(string groundPath, MapRelief relief)
        {
            Color32[] pixels = ReadPicture(groundPath, out int width, out int height);
            int scale = width / relief.Width;
            var painted = new bool[relief.Width * relief.Height];
            for (int y = 0; y < height; y++)
            {
                for (int x = 0; x < width; x++)
                {
                    if (pixels[y * width + x].a > 0)
                    {
                        // 텍스처는 아랫줄부터, 높이 지도는 윗줄부터 센다.
                        int row = (height - 1 - y) / scale;
                        painted[row * relief.Width + x / scale] = true;
                    }
                }
            }

            return painted;
        }

        private static void AddRenderer(Transform parent, Mesh mesh, Material material)
        {
            Transform ground = WebGameImporter.Child(parent, "Ground");
            ground.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = ground.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            renderer.receiveShadows = true;
        }

        /// <summary>
        /// 바닥 그림에 장식을 겹친 그림과 그 그림을 입힌 재질(해를 받는 Sprite Lit 3D의 카드 메시 모드).
        /// 노멀맵을 구운 맵이면 그림 옆에 노멀맵(이름_normal.png)도 굽고 재질이 읽게 한다.
        /// </summary>
        private static Material Paint(string name, string groundPath, string decalFolder, DecalData[] decals, MapNormalMaps normalMaps)
        {
            Color32[] canvas = ReadPicture(groundPath, out int width, out int height);
            foreach (DecalData decal in decals)
            {
                Overlay(canvas, width, height, $"{decalFolder}/{decal.image}.png", decal.left, decal.top);
            }

            string path = $"{Folder}/{name}.png";
            WritePicture(path, canvas, width, height);
            if (normalMaps.Enabled)
            {
                PaintNormalMap(BakedNormalMap(groundPath), decalFolder, decals, $"{Folder}/{name}_normal.png");
            }

            Material material = FieldSprites.CardMeshMaterial(FieldSprites.ImportPicture(path), name);
            if (!FieldSprites.HasHoles(canvas))
            {
                FieldSprites.MakeSolid(material);
            }

            normalMaps.ReadInto(material);
            return AssetFiles.Save(material, $"{Folder}/{name}.mat");
        }

        /// <summary>바닥의 노멀맵에 장식마다 그 노멀맵을 장식 그림의 알파만큼 겹쳐(그림에 장식을 겹친 것과 같은 자리) path에 쓴다.</summary>
        private static void PaintNormalMap(string groundNormalPath, string decalFolder, DecalData[] decals, string path)
        {
            Color32[] canvas = ReadPicture(groundNormalPath, out int width, out int height);
            foreach (DecalData decal in decals)
            {
                string picturePath = $"{decalFolder}/{decal.image}.png";
                Color32[] picture = ReadPicture(picturePath, out int decalWidth, out int decalHeight);
                Color32[] normals = ReadPicture(BakedNormalMap(picturePath), out int normalWidth, out int normalHeight);
                if (normalWidth != decalWidth || normalHeight != decalHeight)
                {
                    throw new InvalidDataException($"장식의 노멀맵 크기가 그림과 다르다: {picturePath}");
                }

                ForEachCovered(width, height, decalWidth, decalHeight, decal.left, decal.top, (under, over) =>
                {
                    if (picture[over].a > 0)
                    {
                        canvas[under] = BlendNormals(canvas[under], normals[over], picture[over].a / 255f);
                    }
                });
            }

            WritePicture(path, canvas, width, height);
        }

        /// <summary>Tools/HD2D/normal_maps.py가 그림 옆에 구운 노멀맵.</summary>
        private static string BakedNormalMap(string picturePath)
        {
            return FieldSprites.NormalMapPath(picturePath) ?? throw new FileNotFoundException($"구운 노멀맵이 없다(Tools/HD2D/normal_maps.py로 맵을 다시 굽는다): {picturePath}");
        }

        /// <summary>노멀맵 두 화소(OpenGL 방식으로 담은 방향)를 섞는다. 섞은 방향은 길이가 줄므로 다시 1로 맞춘다.</summary>
        private static Color32 BlendNormals(Color32 under, Color32 over, float amount)
        {
            Vector3 normal = Vector3.Lerp(Decode(under), Decode(over), amount).normalized;
            return new Color32(Encode(normal.x), Encode(normal.y), Encode(normal.z), 255);
        }

        private static Vector3 Decode(Color32 pixel)
        {
            return new Vector3(pixel.r / 127.5f - 1f, pixel.g / 127.5f - 1f, pixel.b / 127.5f - 1f);
        }

        private static byte Encode(float component)
        {
            return (byte)Mathf.RoundToInt((component + 1f) * 127.5f);
        }

        /// <summary>장식 그림을 그림 px 자리(left, top: 왼쪽 위 기준)에 알파로 겹친다.</summary>
        private static void Overlay(Color32[] canvas, int width, int height, string path, int left, int top)
        {
            Color32[] pixels = ReadPicture(path, out int decalWidth, out int decalHeight);
            ForEachCovered(width, height, decalWidth, decalHeight, left, top, (under, over) =>
            {
                Color32 below = canvas[under];
                Color32 above = pixels[over];
                float a = above.a / 255f;
                canvas[under] = new Color32((byte)Mathf.Lerp(below.r, above.r, a), (byte)Mathf.Lerp(below.g, above.g, a), (byte)Mathf.Lerp(below.b, above.b, a),
                    (byte)Mathf.Max(below.a, above.a));
            });
        }

        /// <summary>
        /// 장식 그림(decalWidth × decalHeight)을 바닥 그림의 px 자리(left, top: 왼쪽 위 기준)에 놓았을 때, 장식이 덮는 바닥 화소마다
        /// (바닥 화소 번호, 장식 화소 번호)로 visit을 부른다. 번호는 텍스처 순서(아랫줄부터)다.
        /// </summary>
        private static void ForEachCovered(int width, int height, int decalWidth, int decalHeight, int left, int top, System.Action<int, int> visit)
        {
            for (int row = 0; row < decalHeight; row++)
            {
                int y = top + row;
                if (y < 0 || y >= height)
                {
                    continue;
                }

                for (int column = 0; column < decalWidth; column++)
                {
                    int x = left + column;
                    if (x >= 0 && x < width)
                    {
                        visit((height - 1 - y) * width + x, (decalHeight - 1 - row) * decalWidth + column);
                    }
                }
            }
        }

        private static Color32[] ReadPicture(string path, out int width, out int height)
        {
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            texture.LoadImage(File.ReadAllBytes(path));
            Color32[] pixels = texture.GetPixels32();
            width = texture.width;
            height = texture.height;
            Object.DestroyImmediate(texture);
            return pixels;
        }

        private static void WritePicture(string path, Color32[] pixels, int width, int height)
        {
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false);
            texture.SetPixels32(pixels);
            File.WriteAllBytes(path, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
        }
    }
}
