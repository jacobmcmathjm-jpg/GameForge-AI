"""Optional desktop monitor for the fixed classroom workflow. Python 3.11+ with Tk."""
import json,os,subprocess,sys,shutil
from pathlib import Path
import tkinter as tk
from tkinter import filedialog,messagebox,ttk

HERE=Path(__file__).resolve().parent
HOME=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'ForgeCoreV7'
CONFIG=HOME/'last-session.json'
root=tk.Tk()
root.title('ForgeCore    /    Classroom studio')
root.geometry('790x595')
root.minsize(710,540)
root.configure(bg='#101c25')
panel=tk.Frame(root,bg='#101c25')
panel.pack(fill='both',expand=True,padx=26,pady=18)
panel.columnconfigure(1,weight=1)
def label(row,text,colour='#c6dce2',size=11,span=1):
    widget=tk.Label(panel,text=text,bg='#101c25',fg=colour,font=('Segoe UI',size),anchor='w',justify='left')
    widget.grid(row=row,column=0,columnspan=span,sticky='ew',pady=5)
    return widget
label(0,'FORGECORE    /    LOCAL WORKER     7.25', '#efbb77',10,3)
label(1,'History classroom', '#ffffff',22,3)
values={}
try:settings=json.loads(CONFIG.read_bytes())
except (OSError,ValueError):settings={}
def entry(row,key,default):
    label(row,key)
    val=values[key]=tk.StringVar(value=settings.get(key,default))
    ttk.Entry(panel,textvariable=val).grid(row=row,column=1,sticky='ew',padx=10)
    def browse():
        chosen=filedialog.askopenfilename() if key=='Blender' else filedialog.askdirectory()
        if chosen:val.set(chosen)
    ttk.Button(panel,text='Browse',command=browse).grid(row=row,column=2)
entry(2,'V6 project','')
entry(3,'Blender',shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 4.3\blender.exe')
entry(4,'Output',str(HOME/'History01'))
label(5,'One room per line    /    day or night    /    8, 10 or 12 seats','#efbb77',11,3)
jobs=tk.Text(panel,height=3,font=('Segoe UI',11),padx=8,pady=5)
jobs.grid(row=6,column=0,columnspan=3,sticky='ew')
jobs.insert('1.0',settings.get('jobs','Day classroom with 10 seats\nNight classroom with 8 seats'))
bar=tk.Frame(panel,bg='#101c25');bar.grid(row=7,column=0,columnspan=3,sticky='ew',pady=12)
status=label(8,'Ready. Choose an extracted NightRegister folder.', '#ffffff',13,3)
stats=label(9,'',span=3)
hint=label(10,'Changed plans need a fresh output folder. Closing this window leaves the worker running.',size=10,span=3)
proc=None
work=None
def start(resume=False):
    try:import PIL
    except ImportError:
        messagebox.showerror('Quality checks require Pillow','Run py -3 -m pip install "Pillow>=10,<14" before starting the V7.25 worker.')
        return
    global proc,work
    if proc and proc.poll() is None:return
    try:
        config={k:v.get().strip() for k,v in values.items()}
        config['jobs']=jobs.get('1.0','end').strip()
        from classroom import prompt
        briefs=[line.strip() for line in config['jobs'].splitlines() if line.strip()]
        for line in briefs:prompt(line)
        if not briefs or not config['Output']:raise ValueError('Enter a job and a dedicated output folder.')
        project=Path(config['V6 project']).resolve()
        exe=Path(config['Blender']).resolve()
        work=Path(config['Output']).resolve()
        if not (project/'Sources/Bellwether.glb').is_file() or not exe.is_file():raise ValueError('Check the project and Blender paths.')
        if work.is_relative_to(project) or project.is_relative_to(work):raise ValueError('Choose a separate output folder.')
        if resume and (not (work/'queue.json').exists() or read_status().get('stage')=='complete'):return
        work.mkdir(parents=True,exist_ok=True)
        HOME.mkdir(parents=True,exist_ok=True)
        if not resume:
            from trial import write
            write(CONFIG,config)
        args=[sys.executable,str(HERE/'engine.py'),str(project),str(work),'--blender',str(exe)]
        if not resume:
            for line in briefs:args.extend(['--room',line])
        with (HOME/'worker.log').open('a') as log:
            proc=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        status.configure(text='Starting worker...')
    except Exception as e:messagebox.showerror('Cannot start',str(e))
def read_status():
    if not work:return {}
    try:return json.loads((work/'status.json').read_bytes())
    except (ValueError,OSError):return {}
def tick():
    data=read_status()
    if proc and proc.poll() not in (None,0):
        status.configure(text='Stopped. Check the worker log in '+str(HOME),wraplength=680)
    elif data:
        status.configure(text=str(data['stage']).upper()+'    '+str(data.get('job',''))+'    '+str(data.get('brief',data.get('release',''))))
    if data:
        stats.configure(text='CPU  {}%     RAM free  {} MB     GPU  {}%     VRAM free  {} MB'.format(*(data.get(k,'—') for k in ['cpu','availableMB','gpu','freeVRAM'])))
    root.after(1200,tick)
def show():
    target=work or Path(values['Output'].get())
    if target.is_dir() and os.name=='nt':os.startfile(str(target))
def signin():
    if os.name!='nt':return
    # User-controlled shortcut, no elevated privileges. Remove with the same button.
    shortcut=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup/ForgeCoreRoomResume.cmd'
    marker='@rem ForgeCore V7 local classroom resume'
    if shortcut.exists():
        if not shortcut.read_text().startswith(marker):return messagebox.showerror('Conflict','Another file uses this name.')
        if messagebox.askyesno('Disable','Remove the ForgeCore sign-in launcher?'):shortcut.unlink()
    elif CONFIG.exists() and messagebox.askyesno('Resume at Windows sign-in','Launch the last unfinished classroom queue at your next sign-in? Keep the scripts in this folder. Click again to remove.'):
        cmd=subprocess.list2cmdline([sys.executable,str(Path(__file__).resolve()),'--resume'])
        if any(c in cmd for c in '%!&|<>^()'):return messagebox.showerror('Folder','Use simple folder names for sign-in recovery.')
        with shortcut.open('x',encoding='ascii') as f:f.write(marker+'\n@'+cmd+'\n')
    elif not CONFIG.exists():messagebox.showinfo('Start first','Start a queue before enabling sign-in recovery.')
from panel import open_review
for title,func in [('Start / resume',start),('Open output',show),('Review room',lambda:open_review(root)),('Sign-in recovery on / off',signin)]:
    ttk.Button(bar,text=title,command=func).pack(side='left',padx=4)
if '--resume' in sys.argv:
    work=Path(settings.get('Output',str(HOME/'History01')))
    if read_status().get('stage')=='complete' or not (work/'queue.json').exists():sys.exit(0)
    start(True)
tick()
root.mainloop()
