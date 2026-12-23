# Classroom studio 7.2

This standalone companion shares the original V7 bell worker. The WPF desktop app and the V6 project remain unchanged. Use trusted local copies of NightRegister-Unity-06 and Blender. Install Pillow once for V7.25 using py -3 -m pip install "Pillow>=10,<14". Read QUALITY.md before running. No network calls or paid services are used during generation.

## Windows

1. Extract the worker ZIP to a permanent folder. Extract V6 separately. Install Python 3.11+ with Tk and the py launcher, and Blender 4.3.2.
2. Double-click Start-Classroom.cmd. Select the NightRegister folder containing Sources and Assets, then the installed blender.exe. Choose an empty, dedicated output folder outside the game. Keep a few GB of free space.
3. Enter one line per room. Use Day classroom with 10 seats or Night classroom with 8 seats. Day and night, 8, 10 and 12 seats are supported. The grammar selects a deterministic recipe. No language model is involved.
4. Start the queue. Use the same settings to resume. Check status.json, events.jsonl and job-000.json in the output folder. Each job record identifies its current room folder. Abandoned attempts are retained for diagnosis. Visual and rights review remain pending.
5. Optional sign-in recovery is off by default. After starting a job, use the sign-in button and confirm to create ForgeCoreRoomResume.cmd under your Windows user Startup folder. It reopens the most recently configured unfinished queue at sign-in, not before login. Press the same button to remove it before moving or deleting the worker. Keep the scripts and output on a trusted local disk. Use simple ASCII paths for this option. A separate config and log live in the ForgeCoreV7 folder under LocalAppData.

## Portable command line

From this directory using Python 3.11 or newer with Blender on PATH

    python engine.py /path/to/NightRegister /path/to/new-output --room "Day classroom with 10 seats" --room "Night classroom with 8 seats"
    python engine.py /path/to/NightRegister /path/to/new-output

Pass --blender with a full executable path if needed. Use --device cpu to force CPU. Reuse a queue for the same project and prompts only. New layouts require a new folder. No two workers may write the same folder. The lock is per queue, so do not launch parallel queues on a single GPU. Run test_trial.py and test_engine.py with the extracted V6 directory argument.

## Unity handoff

Open the generated Unity folder with Unity Hub using editor 6000.5.5f1 and Built-in rendering. Review the supplied editor script before running. After compilation choose ForgeCore > Build classroom. This creates a unique Assets/Classroom_... folder with native meshes, materials and History.unity. Open the saved scene by itself to avoid the default scene camera. This is an editable static visual study with world-space mesh vertices, no character controller, collision or missions. Lights differ from Blender. Unity compilation, graphics and Windows sign-in behaviour still require a Windows test. Classroom.glb is also usable separately.

## Scope and evidence

The planner reuses V6 History 101 shell, teaching furniture and nine Poly Haven maps. It rearranges desks and chairs, adds notebooks and pencils and attaches the V7 bell. No changes are made to V6. For the layout gate, a 10 cm grid tests a quarter-metre clearance to selected floor furniture from the doorway and reachability near chairs and teacher desk. It cannot prove every seated pose or wall attachment. The export gate checks finite vertex data, material and index bounds, relative texture links, preview framing file markers and equality of triangle totals between the GLB and Unity transfer. This does not certify appearance or a Unity build.

Memory is checked before stages. Below 2 GiB available RAM, the worker waits up to roughly five minutes then stops. Below 3 GiB free NVIDIA memory it selects CPU. Telemetry is sampled between stages and every five seconds during classroom rendering. GPU reporting uses nvidia-smi when installed in the standard location. Unknown readings do not prove availability. OptiX and CUDA discovery runs in Blender. Failed render or technical validation gets up to two CPU retries using a new folder. Invalid prompts, impossible plans, input failures or repeated errors stop the queue. Resume starts a failed room again, retaining completed jobs with matching fingerprints. There is no automatic aesthetic scoring, online generation, phone control or guaranteed multi-day uptime.

Poly Haven assets, CC0
https://polyhaven.com/a/wood_table_001
https://polyhaven.com/a/concrete_floor_02
https://polyhaven.com/a/plastered_wall_02
