# ForgeCore V7 local asset trial

A standalone developer tool for the Night Register V6 handoff. This is separate from the WPF host, agent tools, approval flow and Unity bridge. It runs a single fixed four-stage queue. No payments, network requests, shell command plans, automatic imports or rights decisions.

## Windows

Extract NightRegister-Unity-06.zip. Locate the NightRegister folder containing both Assets and Sources. Install Python 3.11 or newer with the py launcher and Blender 4.3 (tested with 4.3.2 on Linux). Drag that folder onto Start-V7.cmd. For other install locations set BLENDER_EXE to your trusted blender.exe first. The launcher opens Bell.png on success. It writes to %LOCALAPPDATA%\ForgeCoreV7\BellTrial. The Unity project is read only. No other Python packages are needed.

Alternatively in this directory, using a dedicated empty local output path outside the project, run

    py -3 trial.py "D:\ForgeCore\Workspace\NightRegister" "D:\ForgeCore\V7Test" --blender "C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"

On Linux substitute python3 and use local paths. If Blender is on PATH omit --blender. Use --device cpu to force CPU. The default tries OptiX then CUDA discovery, selecting one compatible device or CPU. If the auto preview process fails or times out, one new CPU process is attempted. Each invocation is limited to 30 minutes. Device selection in device.json is not a GPU performance measurement.

## What it does

1. Fingerprint 14 V6 inputs and inspect the GLB headers, scene triangle counts, expected room and mission counts, Search clip and grid length. This is a compatibility check, not full glTF validation or visual QA.
2. Build an original school bell with Blender and export Bell.blend and Bell.glb. The V6 project is a reference and test fixture. This recipe does not extract or replace its props.
3. Re-import the GLB for a studio render. Bell.png includes a studio wall that is not in the GLB.
4. Write catalogue.json with the measured dimensions, hashes and pending reviews. The catalogue is evidence for a future import, not permission to place the asset. The Unity scene remains unchanged.

## Recovery and checks

Use --stop-after audit, make or preview for staged work. Run the same command again without that flag to continue. On interruption, allow Blender to close before relaunching. A process lock serialises one work directory. Each task has a separate working directory with logs. State is committed with atomic file replacement. Failed jobs start again from the previous complete stage. Restart is manual. No service starts at boot. Treat state.json as authoritative and only use a complete catalogue after a successful run. The folder is disposable. Changed inputs, recipes, Blender executable or device settings invalidate prior work. Copy files elsewhere before editing. Do not use an untrusted work folder.

    py -3 test_trial.py "D:\ForgeCore\Workspace\NightRegister"

Tests use V6 inputs. Failure and fallback paths are simulated. To exercise real Blender run trial.py as above. This first trial does not monitor VRAM, run generative models, schedule a multi-day game build or expose remote control.
