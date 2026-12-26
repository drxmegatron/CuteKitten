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

## Stage 9: continuous stories and contact-safe transitions

`tools/motion_sequence.cjs` composes the Stage 8 actions with a stationary
observe/breathe action and a one-front-paw probe. A seeded story builder has
three modes (curious, playful and relaxed) with different action choices,
variable timing and probe paw/reach. The curious story transitions directly
from the end of a crouched stalk to a crouched pounce preparation instead of
standing between them. A bridge joins the landing pose to the next action.
Transitions interpolate the actual procedural body and tail controls; all four
limbs are re-solved against their calibrated lengths and unchanged world
stance anchors. The builder rejects unsafe or incompatible stance joins.
Short endpoint time-warps ease the action velocity down and back up without
changing the internal trajectory. Secondary motion includes breathing,
head tilt, blink, tail movement and an exploratory paw lift.

These are preplanned offline stories, not adaptive desktop AI or arbitrary
midair blending. Only compatible planted poses may be bridged. Stage 10
still needs runtime scheduling, collision and Windows/ARM64 performance
testing. No production sprite, artwork, renderer, or head tracker is modified.

```
node --test tools/test_skeletal_rig.cjs tools/test_ik_motion.cjs tools/test_motion_sequence.cjs
node tools/render_sequence_preview.cjs
ffmpeg -framerate 30 -i sequence_preview_frames/%04d.png -c:v libx264 -pix_fmt yuv420p stage9.mp4
```

## Stage 10: optional real-time desktop scheduling

The Tkinter pet can now select a curious, playful or relaxed Stage 9 routine
at runtime based on energy, hunger, affection and available ground space.
The existing 304×240 sprite window and 0.58 artwork scale are preserved.
Pre-rendered transparent 20 fps frames have paired root offsets; horizontal
travel is applied to the native overlay rather than baked into a moving
image inside a fixed window. Native physics, toy play, user interactions,
quiet/focus mode and non-silver coats take priority. Only idle, ground-level
poses are eligible, including the desktop-awareness ground surface. The
existing scheduler does not advance underneath a playing sequence.
The first and last cached frames are the exact approved idle PNG. A small
random playback-rate variation and mood selection occur at runtime; this is
not live joint solving or arbitrary action selection inside a story.

### Local testing

1. Close Ginger and switch to the experimental branch:
   `git switch skeletal-lab` (if needed first `git fetch origin` and
   `git switch --track origin/skeletal-lab`), then `git pull --ff-only`.
2. Place `CuteKitten_Stage10_Motion_Pack.zip` beside `pet.py` (do not extract
   the inner zip). The workflow produces this optional one-time cache,
   available in its Stage 10 motion pack artifact. A separately supplied
   copy of that exact filename also works.
3. Run the usual Start_Pet.cmd. Right-click and choose **Try lifelike routine**
   or turn on **Lifelike motion (experimental)** for autonomous movement.
   The demo waits for an eligible idle moment. Original silver coat and
   roaming must be enabled; place Ginger on the taskbar/ground.
4. Toggle off at any time to return to the legacy animations.

The downloaded cache is read directly and contains no executable code. The
app validates its manifest, dimensions and bounded trajectories. Missing,
incompatible or unreadable caches fall back to the legacy player. New
assets are separate derived frames; original art and v6.4.3 seated
head-tracking assets/code remain untouched. Other coat packs, seated gaze,
ledges, live FK/IK and continuous user-interruption blending are not part
of this integration. An immediate interruption can snap back to the legacy
pose; it never overrides the user action. Native ARM64/Tk rendering
performance still needs device testing.

### Build cache (development only)

After `python prepare_assets.py`, install the pinned canvas package on a
development machine and generate the cache:
```
npm install --prefix tools --no-save --no-package-lock @napi-rs/canvas@0.1.100
node tools/render_runtime_pack.cjs lifelike_frames
python tools/zip_runtime_pack.py
python -m unittest discover
```

No Node.js, Python packages or network access required for the pet itself.
