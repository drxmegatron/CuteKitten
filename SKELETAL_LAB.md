# Experimental skeletal rig — Stages 6 and 7

This development-only branch extends Ginger's existing procedural drawing rig,
not the Windows Tkinter runtime. No approved sprite, coat, head asset, or head
tracking source is replaced. The ordinary `sprite()` renderer remains the default;
only the separate `rigPose()` and `drawRig()` interfaces opt in. Supported
experimental body actions are idle, walk and run. Existing sitting, head gaze,
grooming, jumping, and sleeping animations remain unchanged.

## Motion source

`tools/extract_body_motion.py` samples the existing Vuena CC0 cat GLB's 19-bone
skeleton and 12 clips, honoring STEP and LINEAR interpolation and quaternion
SLERP. It projects selected body tracks to normalized curves in
`tools/rig_curves.json`; no source mesh, textures or new artwork are used.
Paw endpoints are estimated by extending terminal leg bones; this is not a
motion capture dataset. See `tools/VUENA_LICENSE.txt` and `ASSET_CREDITS.txt`.

To reproduce the curves after installing the original bundled assets:
```
python -m pip install numpy scipy
python tools/extract_body_motion.py
```
Those dependencies are development-only.

## Joint interface

`rigPose(name,time,duration,{strength:1,automatic:true})` returns the original
pose with bounded independent leg, spine and tail controls. Manual controls
are normalized -1..1; `body` supports spine, tailBase, tailTip and tailLift;
`legs` maps existing indices 0,4,8,12 to pawX/pawY, kneeX/kneeY and
wristX/wristY (the rear wrist is the hock). Default strength is zero.
Manual or source-driven leg adjustments operate only during existing lifted
steps, keeping original planted contacts and travel intact. The controls fade
at pose seams. Idle permits body and tail adjustments only.

Run the dependency-free regression suite:
```
node --test tools/test_skeletal_rig.cjs
```

Next stage: length-constrained inverse kinematics and ground reaction/contact
testing. Stage 7 only provides bounded pose controls; it is not a new runtime
skeleton or a solution for existing run-cycle foot sliding.
