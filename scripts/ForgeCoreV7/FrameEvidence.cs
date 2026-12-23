using System;
using System.IO;
using UnityEngine;

// Only runs when explicitly requested in a Windows player of this generated study.
public sealed class FrameEvidence : MonoBehaviour {
    public string candidate;
    [Serializable] class Sample {
        public string candidate, device, build, utc;
        public int width, height, memoryMB;
        public float[] milliseconds;
    }
    Sample sample;
    int frames;
    double last;
    string message="F10   /   Measure stationary classroom";
    void Update(){
        if(sample==null){
            if(!Input.GetKeyDown(KeyCode.F10))return;
            if(Application.platform!=RuntimePlatform.WindowsPlayer || Screen.width!=1920 || Screen.height!=1080){
                message="Run in a Windows player at 1920 x 1080.";
                return;
            }
            sample=new Sample{candidate=candidate,device=SystemInfo.graphicsDeviceName,
                build=Application.buildGUID,utc=DateTime.UtcNow.ToString("o"),width=1920,height=1080,
                memoryMB=SystemInfo.graphicsMemorySize,milliseconds=new float[600]};
            frames=-120;last=Time.realtimeSinceStartupAsDouble;
        }
        if(!Application.isFocused || Screen.width!=1920 || Screen.height!=1080){
            message="Focus or resolution changed. F10 to restart.";sample=null;return;
        }
        double now=Time.realtimeSinceStartupAsDouble;
        if(frames>=0)sample.milliseconds[frames]=(float)((now-last)*1000);
        last=now;
        if(++frames!=600)return;
        try{
            string path=Path.Combine(Application.persistentDataPath,"QA-"+Guid.NewGuid().ToString("N")+".json");
            File.WriteAllText(path,JsonUtility.ToJson(sample));
            message=path;Debug.Log(path);
        }catch(Exception e){message=e.Message;}
        sample=null;
    }
    void OnGUI(){GUI.Box(new UnityEngine.Rect(12,12,Screen.width-24,38),
        sample==null?message:"Measuring classroom   /   "+Math.Max(0,frames)+" of 600");}
}
