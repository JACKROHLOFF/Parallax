"""video_samples.py FOLDER: small H.264 and HEVC films as bare packets (.pk), and the right pictures' checksums (.want), made by FFmpeg."""
import json, struct, subprocess, sys, zlib

out = sys.argv[1]
for name,codec,size,extra in (("h264",["-c:v","libx264"],"640x360",[]),("h264-1080",["-c:v","libx264","-bf","3"],"1920x1080",[]),("hevc-1080",["-c:v","libx265","-x265-params","log-level=0","-tag:v","hvc1"],"1920x1080",[])):
    f=f"{out}/{name}.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"testsrc2=size={size}:rate=30:d=4",*codec,"-pix_fmt","yuv420p",f],check=True)
    j=json.loads(subprocess.run(["ffprobe","-v","error","-show_packets","-show_entries","packet=pts,pos,size:stream=extradata_size,width,height","-of","json",f],capture_output=True,text=True,check=True).stdout)
    d=open(f,"rb").read(); tag=b"avcC" if "h264" in name else b"hvcC"; at=d.index(tag); n=struct.unpack(">I",d[at-4:at])[0]; ex=d[at+4:at-4+n]
    w,h=map(int,size.split("x")); P=sorted(int(p["pts"]) for p in j["packets"]); rank={v:i for i,v in enumerate(P)}
    with open(f"{out}/{name}.pk","wb") as o:
        o.write(struct.pack("<4I",1 if "h264" in name else 2,w,h,len(ex))+ex+struct.pack("<I",len(j["packets"])))
        for p in j["packets"]: b=d[int(p["pos"]):int(p["pos"])+int(p["size"])]; o.write(struct.pack("<2I",rank[int(p["pts"])],len(b))+b)
    raw=subprocess.run(["ffmpeg","-v","error","-i",f,"-f","rawvideo","-pix_fmt","nv12","-"],capture_output=True,check=True).stdout; k=w*h*3//2
    open(f"{out}/{name}.want","w").write("".join(f"{i} {zlib.crc32(raw[i*k:(i+1)*k]):08x}\n" for i in range(len(raw)//k)))
    print(name,len(P),"frames; decode order",[rank[int(p["pts"])] for p in j["packets"]][:8])
