"""Human review for the static classroom worker. Approval is never inferred."""
import json,os,shutil,tempfile
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox

def open_review(parent):
    try:
        from PIL import Image,ImageTk
        import release,quality
        chosen=filedialog.askdirectory(title='Select the completed room folder containing quality.json')
        if not chosen:return
        room=Path(chosen)
        identity=release.inspect(room)
    except Exception as e:
        messagebox.showerror('Release held',str(e))
        return
    win=tk.Toplevel(parent)
    win.title('Production review    /    '+identity[:12])
    win.geometry('940x640')
    win.columnconfigure(0,weight=1)
    left=ttk.Frame(win,padding=12);left.grid(row=0,column=0,sticky='nsew')
    right=ttk.Frame(win,padding=12);right.grid(row=0,column=1,sticky='nsew')
    ttk.Label(left,text='TECHNICAL PASS     /     RELEASE HELD',font=('Segoe UI',13,'bold')).pack(anchor='w')
    tabs=ttk.Notebook(left);tabs.pack(pady=12)
    views=[(name,room/name) for name in quality.SHOTS]
    ref=Path(__file__).with_name('Reference.png')
    if ref.exists() and quality.digest(ref)==json.loads(quality.BASE.read_bytes())['lighting']['day']['sha256']:
        views.insert(0,('V7.2 baseline',ref))
    for title,file in views:
        with Image.open(file) as im:
            im.thumbnail((480,320))
            photo=ImageTk.PhotoImage(im)
        tab=ttk.Label(tabs,image=photo);tab.photo=photo
        tabs.add(tab,text=title.replace('.png',''))
    ttk.Label(left,text='Inspect the full images and the actual Unity player.\nUse a separate copy of the Unity folder for testing.\nKeep this candidate unchanged.',justify='left').pack(anchor='w')
    def stage():
        path=filedialog.askdirectory(title='Choose parent folder for a clean Unity test copy')
        if not path:return
        try:
            target=Path(path).resolve()/('Test-'+identity[:12])
            if target.is_relative_to(room.resolve()):raise ValueError('Choose a folder outside the candidate')
            shutil.copytree(room/'Unity',target)
            messagebox.showinfo('Unity test copy',str(target),parent=win)
        except Exception as e:messagebox.showerror('Copy failed',str(e),parent=win)
    ttk.Button(left,text='Create Unity test copy',command=stage).pack(pady=7,anchor='w')
    ttk.Button(left,text='Open full images',command=lambda:os.startfile(str(room))).pack(anchor='w')
    fields={}
    for i,(key,title) in enumerate([('reviewer','Reviewer'),('visualNotes','Visual findings'),('licenceEvidence','Rights evidence')]+[(k,k+'   /   '+str(v)+'+') for k,v in release.LIMITS.items()]):
        ttk.Label(right,text=title).grid(row=i,column=0,sticky='w',pady=5)
        fields[key]=ttk.Entry(right,width=22);fields[key].grid(row=i,column=1)
    ttk.Label(right,text='Minimum average 92 / 100').grid(row=8,columnspan=2,sticky='w',pady=8)
    checks={}
    for i,(key,title) in enumerate([('allViewsInspected','I checked all three views'),('unityInspected','I checked this build in Unity'),('rightsConfirmed','I confirmed the asset rights'),('noVisibleDefects','I found no blocking defects'),('approve','I approve this exact static room')]):
        checks[key]=tk.BooleanVar(value=False)
        ttk.Checkbutton(right,text=title,variable=checks[key]).grid(row=9+i,columnspan=2,sticky='w',pady=2)
    def export():
        try:
            form=dict(candidate=identity,scores={k:int(fields[k].get()) for k in release.LIMITS})
            form.update({k:f.get() for k,f in fields.items() if k not in release.LIMITS})
            form.update({k:v.get() for k,v in checks.items()})
            path=filedialog.askopenfilename(title='Choose F10 frame evidence from this test build',filetypes=[('Frame evidence','*.json')])
            if not path:return
            log=Path(path)
            form['build']=json.loads(log.read_bytes())['build']
            release.human(form,identity)
            if not messagebox.askyesno('Confirm build','Did you review build '+form['build']+'?',parent=win):return
            name=filedialog.asksaveasfilename(title='New reviewed archive',defaultextension='.zip')
            if not name:return
            with tempfile.TemporaryDirectory() as tmp:
                review=Path(tmp)/'review.json'
                review.write_text(json.dumps(form))
                release.export(room,review,log,Path(name))
            messagebox.showinfo('Reviewed archive created',str(name),parent=win)
            win.destroy()
        except Exception as e:messagebox.showerror('Release held',str(e),parent=win)
    ttk.Button(right,text='Check F10 evidence and export',command=export).grid(row=15,columnspan=2,pady=15)
