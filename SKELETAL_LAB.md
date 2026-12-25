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

Stage 8 adds length-constrained inverse kinematics and ground reaction/contact
testing. Stage 7 only provides bounded pose controls; it is not a new runtime
skeleton or a solution for existing run-cycle foot sliding.

## Stage 8: contact-constrained new choreography

`tools/ik_motion.cjs` exposes `actionPose(name,time)` and
`drawAction(ctx,sheet,name,time,x,y,size)`. Three original development actions
are available: `stalk` (5.4s), `pounce` (3.6s), and `long_stretch` (5.8s).
They are not replacements for the production clips and are not called from
the desktop runtime. Each uses the original side-view head, fur, and body
renderer. Independent limb lengths are calibrated from the approved standing
pose; analytic two-bone IK solves knee/elbow and wrist/hock positions, using
a fixed distal paw offset. Stance targets are locked in world coordinates,
and swing targets ease between anchors. Stalking and pouncing translate the
root; the pounce also has a separate vertical root trajectory. The stretch
keeps the hind paws planted while the front paws move forward one at a time.
Each sequence ends in the exact original standing pose. No seated v6.4.3
head assets or gaze controller are modified.

The solver reports unreachable targets rather than silently treating them as
solved; tests reject any reach error in these choreographies. The rig
preserves mathematical limb lengths, but the painter uses stylized fur
contours rather than a skinned mesh; it does not represent real feline anatomy.
The new actions are author-designed, not animal motion capture. The existing
run animation is unchanged, and the new routines have not been integrated
with desktop collision, window bounds, or runtime scheduling.

Run both development test files with Node:
```
node --test tools/test_skeletal_rig.cjs tools/test_ik_motion.cjs
```

To generate the development preview PNG sequence (requires the existing
`tools/kitten.png` from artwork preparation and the development-only
`@napi-rs/canvas` package):
```
node tools/render_ik_preview.cjs
ffmpeg -framerate 30 -i ik_preview_frames/%04d.png -c:v libx264 -pix_fmt yuv420p stage8.mp4
```
The preview canvas is intentionally larger than the desktop sprite canvas to
show root motion; runtime bounds integration is a later stage.
