using System;
using System.IO;
using MiniPandoras.World;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace MiniPandoras.Editor.WebGame
{
    /// <summary>
    /// 높낮이가 진짜로 있는 맵의 땅(Tools/PixelGen/highland.py가 맵 폴더에 굽는 terrain.json·terrain.bin·heights.bin).
    /// 위에서 본 바닥 그림을 칸 높이대로 놓은 윗면, 높이가 갈리는 곳의 벼랑과 돌벽, 가장자리에 늘어진 풀, 물을 메시로 짓는다.
    /// 그림은 어디서나 점 하나가 1/64칸이다(Docs/ART_STANDARD.md). 옛 맵의 높이(<see cref="MapRelief"/>, 바닥 그림을 일으키는 방식)와는 다른 길이다.
    /// </summary>
    internal sealed class MapTerrain
    {
        private const string FileName = "terrain";
        private const string AssetFolder = "Assets/MiniPandoras/Art/Terrain";
        private const string WaterShader = "MiniPandoras/Field Water";
        // 바위 면이 해를 이만큼은 마주 봐야 해 그림자를 받는다(집의 벽은 0.1).
        private const float RockGrazingSun = 0.45f;

        private readonly string folder;
        private readonly TerrainData data;
        private readonly byte[] heights;

        private MapTerrain(string folder, TerrainData data, byte[] heights)
        {
            this.folder = folder;
            this.data = data;
            this.heights = heights;
        }

        /// <summary>한 칸을 가로세로 넷으로 나눈 땅 높이(<see cref="GameMap.HeightAt"/>이 읽는 형식).</summary>
        internal byte[] Heights => heights;

        /// <summary>맵 폴더의 입체 땅. 없는 맵이면 null.</summary>
        internal static MapTerrain Load(string folder)
        {
            string path = $"{folder}/{FileName}.json";
            return File.Exists(path)
                ? new MapTerrain(folder, WebGameImporter.ReadJson<TerrainData>(path), File.ReadAllBytes(folder + "/heights.bin"))
                : null;
        }

        /// <summary>맵 안 자리(왼쪽 위 원점, 남쪽이 −y)의 땅 높이(칸).</summary>
        internal float HeightAt(Vector2 mapPoint)
        {
            int column = Mathf.Clamp(Mathf.FloorToInt(mapPoint.x * GameMap.HeightsPerTile), 0, data.columns - 1);
            int row = Mathf.Clamp(Mathf.FloorToInt(-mapPoint.y * GameMap.HeightsPerTile), 0, data.rows - 1);
            int index = (row * data.columns + column) * 2;
            return (heights[index] + heights[index + 1] * 256) / GameMap.HeightUnitsPerTile;
        }

        /// <summary>
        /// 땅을 짓는다. 윗면이 「Ground」이고(미니맵이 이 그림을 읽는다), 나머지는 그 자식이다.
        /// 이름에 @가 있는 것(무너진 담 …)은 땅과 따로 「Stands」에 세워, 인물을 가리면 비치게 한다(OccluderBuilder).
        /// </summary>
        internal void AddGround(Transform root)
        {
            string mapId = Path.GetFileName(folder);
            Directory.CreateDirectory(AssetFolder);
            AssetDatabase.ImportAsset(AssetFolder);
            Transform ground = WebGameImporter.Child(root, "Ground");
            Transform stands = WebGameImporter.Child(root, "Stands");
            using (var reader = new BinaryReader(File.OpenRead($"{folder}/{FileName}.bin")))
            {
                for (int i = 0; i < data.parts.Length; i++)
                {
                    PartData part = data.parts[i];
                    string assetName = $"{mapId}_{part.name.Replace('@', '_')}";
                    Transform child = i == 0 ? ground : WebGameImporter.Child(part.name.Contains("@") ? stands : ground, part.name);
                    child.gameObject.AddComponent<MeshFilter>().sharedMesh = AssetFiles.Save(ReadMesh(reader, part, assetName), $"{AssetFolder}/{assetName}.asset");
                    var renderer = child.gameObject.AddComponent<MeshRenderer>();
                    renderer.sharedMaterial = AssetFiles.Save(MaterialOf(part, assetName), $"{AssetFolder}/{assetName}.mat");
                    renderer.shadowCastingMode = part.shadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
                    renderer.receiveShadows = true;
                }
            }
        }

        private static Mesh ReadMesh(BinaryReader reader, PartData part, string meshName)
        {
            var vertices = new Vector3[part.vertices];
            var normals = new Vector3[part.vertices];
            var uvs = new Vector2[part.vertices];
            var colors = new Color32[part.vertices];
            var triangles = new int[part.indices];
            for (int i = 0; i < vertices.Length; i++)
            {
                vertices[i] = ReadPlace(reader);
            }

            for (int i = 0; i < normals.Length; i++)
            {
                normals[i] = ReadPlace(reader);
            }

            for (int i = 0; i < uvs.Length; i++)
            {
                uvs[i] = new Vector2(reader.ReadSingle(), reader.ReadSingle());
            }

            for (int i = 0; i < colors.Length; i++)
            {
                colors[i] = new Color32(reader.ReadByte(), reader.ReadByte(), reader.ReadByte(), reader.ReadByte());
            }

            for (int i = 0; i < triangles.Length; i++)
            {
                triangles[i] = reader.ReadInt32();
            }

            var mesh = new Mesh { name = meshName, indexFormat = vertices.Length > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, uvs);
            mesh.SetColors(colors);
            mesh.SetTriangles(triangles, 0);
            if (!string.IsNullOrEmpty(part.normal))
            {
                mesh.RecalculateTangents();
            }

            mesh.RecalculateBounds();
            return mesh;
        }

        /// <summary>생성기의 자리(동쪽, 남쪽, 높이)를 맵 프리팹 안 자리로.</summary>
        private static Vector3 ReadPlace(BinaryReader reader)
        {
            float east = reader.ReadSingle();
            float south = reader.ReadSingle();
            float height = reader.ReadSingle();
            return new Vector3(east, -south, 0f) + Upright.Up * height;
        }

        private Material MaterialOf(PartData part, string assetName)
        {
            Texture2D picture = ImportPicture($"{folder}/{part.picture}.png", part.kind != "top", false);
            Material material;
            if (part.kind == "water")
            {
                material = new Material(Shader.Find(WaterShader)) { name = assetName };
                material.SetTexture("_MainTex", picture);
                material.SetTexture("_Ramp", ImportPicture($"{folder}/{part.normal}.png", false, true));
                return material;
            }

            material = part.kind == "face" ? FieldSprites.ModelMaterial(picture, assetName) : FieldSprites.CardMeshMaterial(picture, assetName);
            if (!string.IsNullOrEmpty(part.normal))
            {
                FieldSprites.ReadNormalMap(material, ImportNormal($"{folder}/{part.normal}.png", part.kind != "top"));
            }

            if (part.name == "cliff" || part.name == "bank")
            {
                material.SetFloat("_GrazingSun", RockGrazingSun);
            }

            // 이름에 @묶음이 붙은 것은 인물을 가리면 점을 솎아 비치므로(OccluderBuilder) 알파를 잘라야 한다.
            if (part.kind != "fringe" && !part.name.Contains("@"))
            {
                FieldSprites.MakeSolid(material);
            }

            return material;
        }

        /// <summary>되풀이하는 그림(벼랑·돌벽)은 이어 붙이고, 맵에 한 장인 바닥은 끝에서 멈춘다. 점은 부드럽게 늘인다(인물·소품과 같다).</summary>
        private static Texture2D ImportPicture(string path, bool repeat, bool point)
        {
            Texture2D picture = FieldSprites.ImportPicture(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.wrapMode = repeat ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            importer.filterMode = point ? FilterMode.Point : FilterMode.Bilinear;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(AssetDatabase.GetAssetPath(picture));
        }

        private static Texture2D ImportNormal(string path, bool repeat)
        {
            FieldSprites.ImportNormalMap(path, FilterMode.Bilinear);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.wrapMode = repeat ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        // JsonUtility가 채우는 그릇이라 필드가 공개되어 있고 이름이 JSON 키와 같다.
#pragma warning disable 0649
        [Serializable]
        private sealed class TerrainData
        {
            public int columns;
            public int rows;
            public PartData[] parts;
        }

        [Serializable]
        private sealed class PartData
        {
            public string name;
            /// <summary>"top" 맵에 한 장인 윗면, "face" 면마다 해를 받는 벽(그림을 이어 붙인다), "fringe" 오려 낸 풀 자락, "water" 물.</summary>
            public string kind;
            public string picture;
            /// <summary>노멀맵 그림. 물에서는 빛깔 단계(그림의 값을 이 띠의 색으로 읽는다)다.</summary>
            public string normal;
            public bool shadows;
            public int vertices;
            public int indices;
        }
#pragma warning restore 0649
    }
}
