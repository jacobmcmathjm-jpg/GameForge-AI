# ForgeCore 7.25 | Classroom production checks

Start here for the History 101 worker. This checks static rooms only. The desktop ForgeCore app, standalone bell trial, general Unity imports and other genres do not use this gate. It is a local review workflow, not a tamper-proof attestation system.

## Review the supplied candidate

1. Extract both ZIPs separately. Use Python 3.11+ with Tk. Run py -3 -m pip install "Pillow>=10,<14" once. Do not edit or re-save the original candidate or open its Unity folder directly. Full generation also requires Blender and Night Register V6 as described in CLASSROOM.md.
2. Run Start-Classroom.cmd and choose Review room. Select the directory containing quality.json. Compare the room, desk and doorway views against the V7.2 daylight reference. Reference.png ships with the worker ZIP. The GitHub source contains the reference measurements and digest. To enable its reference tab place the original ForgeCore-72-Day.png beside panel.py as Reference.png.
3. Use Create Unity test copy outside the candidate. Open that copy with Unity 6000.5.5f1, Built-in. In the editor choose ForgeCore > Build classroom, open only the resulting History.unity scene, and add only this scene to a Windows standalone build. Review materials, texture focus, depth, shadows, contact, object scale and camera placement. This isolated shell has no corridor beyond its doorway. Reject if a connected playable room is required.
4. Run the Windows player at 1920 x 1080 on the desktop RTX 3070. Press F10 and retain focus for 120 warmup frames and 600 recorded frames. Note the JSON location shown on screen. Review the actual Windows build before confirming it. Do not mix evidence across builds or rooms.
5. Enter reviewer identity, notes, licence evidence and honest scores. Inspect both Unity and Blender views. For blocking faults leave approval unchecked. Confirm all boxes only when satisfied. Choose Check F10 evidence and export, select the JSON, confirm the build ID and save to a fresh ZIP outside the candidate. Only a successful reviewed export carries receipt.json. The embedded quality.json is the original pre-review snapshot.

Console alternative, from the worker folder

    py -3 release.py ROOM
    py -3 release.py ROOM --template review.json
    py -3 release.py ROOM --export review.json FRAME_LOG.json reviewed.zip

Replace ROOM with the folder containing quality.json. Supply the reviewed build ID from the matching frame log in the form. Tests use synthetic pass conditions only in temporary storage.

## Rules and limits

The queue hashes output files and runs bounded technical checks. A failed render or inspection gets at most two more CPU attempts. Rejected outputs stay in separate attempt folders. These are retries, not autonomous artistic fixes. Changes after review require a new candidate and new evidence. Re-running the same queue verifies previously completed hashes. Use a new work folder for other briefs.

Nine specific 2048 x 2048 maps must match V7.2. Other textures are checked for readability. The grid validates selected floor furniture, entrance and seat access. The Unity transfer is checked for valid indices, coordinates and consistency with GLB triangle totals, plus seat and desk placement and grounding. This does not measure every triangle intersection. The provisional static room budget is 45,000 to 90,000 triangles for the current recipe only.

The preview checker measures contrast, brightness, repeated views and a 16 x 10 luminance comparison. Day and night have separate controls. This is not AI art judgement. Human ratings must reach 90 in geometry, textures, materials and visual realism, 95 in placement and 92 average. A visible blocking defect overrides numeric scores. No animation score applies to a static classroom.

The provisional timing gate requires a 60 fps average, 95th percentile at most 18 ms and maximum at most 50 ms. It measures one camera, not a running game. Reported graphics memory is capacity, not peak usage. The JSON is local evidence, not independently authenticated. The build must come from an unchanged test copy, which is the reviewer's responsibility. There is no automatic publishing, remote approval or rights certification.

## Verification

Run test_trial.py and test_engine.py with the V6 project path, and test_quality.py with a completed room path. Testing in this workspace covered Blender CPU exports, static validation, fault injection and a simulated approval control. Windows UI, actual player compilation and RTX performance remain unverified.
