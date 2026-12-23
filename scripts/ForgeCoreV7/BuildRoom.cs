using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

// Explicit menu command. Generates a new additive scene, never replaces an existing one.
public static class BuildRoom {
    const string Input="Assets/RoomSource/";
    [Serializable] public class Surface { public string label,key; public float[] rgb; public float metal,rough; }
    [Serializable] public class Palette { public Surface[] items; }

    static Texture2D Load(string key,string tag,string folder){
        var t=new Texture2D(2,2,TextureFormat.RGBA32,true,tag!="Diffuse");
        if(!t.LoadImage(File.ReadAllBytes(Input+key+"_"+tag+".bytes")))throw new InvalidDataException(key);
        if(tag=="Rough"){
            var rgba=new Texture2D(t.width,t.height,TextureFormat.RGBA32,true,true);
            var p=t.GetPixels32();
            for(int k=0;k<p.Length;k++)p[k]=new Color32(0,0,0,(byte)(255-p[k].r));
            rgba.SetPixels32(p);rgba.Apply();UnityEngine.Object.DestroyImmediate(t);t=rgba;
        }
        t.anisoLevel=4;
        AssetDatabase.CreateAsset(t,folder+"/"+key+"_"+tag+".asset");
        return t;
    }
    static Material[] Materials(string folder){
        var palette=JsonUtility.FromJson<Palette>(File.ReadAllText(Input+"Materials.json"));
        var mats=new Material[palette.items.Length];
        var cache=new Dictionary<string,Texture2D>();
        Texture2D Map(string key,string tag){
            string id=key+tag;
            if(!cache.ContainsKey(id))cache[id]=Load(key,tag,folder);
            return cache[id];
        }
        for(int i=0;i<mats.Length;i++){
            var src=palette.items[i];
            var m=mats[i]=new Material(Shader.Find("Standard")){name=src.label};
            m.color=new Color(src.rgb[0],src.rgb[1],src.rgb[2]).gamma;
            m.SetFloat("_Metallic",src.metal);m.SetFloat("_Glossiness",1-src.rough);
            if(!string.IsNullOrEmpty(src.key)){
                m.mainTexture=Map(src.key,"Diffuse");
                if(File.Exists(Input+src.key+"_nor_gl.bytes")){
                    m.SetTexture("_BumpMap",Map(src.key,"nor_gl"));m.EnableKeyword("_NORMALMAP");
                    m.SetTexture("_MetallicGlossMap",Map(src.key,"Rough"));m.EnableKeyword("_METALLICGLOSSMAP");
                }
            }
            AssetDatabase.CreateAsset(m,folder+"/Surface"+i+".mat");
        }
        return mats;
    }
    static Vector3 Vec(BinaryReader r)=>new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
    static int Count(BinaryReader r,int max){
        int n=r.ReadInt32();if(n<1||n>max)throw new InvalidDataException("Out of bounds");return n;
    }
    [MenuItem("ForgeCore/Build classroom")]
    public static void Run(){
        if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Exit Play mode first");
        var folder="Assets/Classroom_"+Guid.NewGuid().ToString("N").Substring(0,10);
        if(!AssetDatabase.IsValidFolder("Assets")||string.IsNullOrEmpty(AssetDatabase.CreateFolder("Assets",folder.Substring(7))))throw new IOException(folder);
        var mats=Materials(folder);
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
        UnityEngine.SceneManagement.SceneManager.SetActiveScene(scene);
        using(var r=new BinaryReader(File.OpenRead(Input+"Room.bytes"))){
            int total=Count(r,5000);
            for(int i=0;i<total;i++){
                var o=new GameObject(Encoding.UTF8.GetString(r.ReadBytes(Count(r,512))));
                var mesh=new Mesh{indexFormat=IndexFormat.UInt32};
                int n=Count(r,1000000);
                var v=new Vector3[n];var normals=new Vector3[n];var uv=new Vector2[n];
                for(int k=0;k<n;k++){
                    v[k]=Vec(r);normals[k]=Vec(r);uv[k]=new Vector2(r.ReadSingle(),r.ReadSingle());
                }
                mesh.vertices=v;mesh.normals=normals;mesh.uv=uv;
                int parts=Count(r,512);mesh.subMeshCount=parts;
                var set=new Material[parts];
                for(int j=0;j<parts;j++){
                    set[j]=mats[r.ReadInt32()];
                    var tri=new int[Count(r,3000000)];
                    for(int k=0;k<tri.Length;k++)tri[k]=r.ReadInt32();
                    mesh.SetTriangles(tri,j);
                }
                mesh.RecalculateBounds();mesh.RecalculateTangents();
                AssetDatabase.CreateAsset(mesh,folder+"/Piece"+i+".asset");
                o.AddComponent<MeshFilter>().sharedMesh=mesh;o.AddComponent<MeshRenderer>().sharedMaterials=set;
            }
            if(r.BaseStream.Position!=r.BaseStream.Length)throw new InvalidDataException("Trailing geometry");
        }
        bool day=File.ReadAllText(Input+"Lighting.txt").Trim()=="day";
        RenderSettings.ambientMode=AmbientMode.Flat;
        RenderSettings.ambientLight=Color.white*(day?.55f:.17f);
        foreach(float x in new[]{2f,6f}){
            var light=new GameObject("Lamp").AddComponent<Light>();
            light.transform.position=new Vector3(x,2.91f,4);
            light.type=LightType.Point;light.range=8;light.intensity=day?2f:.65f;
            light.shadows=LightShadows.Soft;light.color=new Color(1,.88f,.7f);
        }
        var cam=new GameObject("Room view").AddComponent<Camera>();
        cam.transform.position=new Vector3(6.6f,1.59f,6.8f);cam.transform.LookAt(new Vector3(1.78f,1.18f,3.4f));
        cam.fieldOfView=57;cam.nearClipPlane=.035f;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=Color.black;
        cam.gameObject.AddComponent<AudioListener>();
        cam.gameObject.AddComponent<FrameEvidence>().candidate=File.ReadAllText(Input+"Candidate.txt").Trim();
        string path=folder+"/History.unity";
        AssetDatabase.SaveAssets();
        if(!EditorSceneManager.SaveScene(scene,path))throw new IOException(path);
        Debug.Log("ForgeCore saved "+path);
    }
}
