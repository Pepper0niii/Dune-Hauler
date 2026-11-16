# tools

- `render.js` + `render.html`: render an STL scene (a `scene.json` written by `cad/renders.py`) to PNG with three.js in
  headless Chromium. `npm install` here first; Playwright's Chromium must be installed.
- `viewer_template.html`: the source of `viewer/analog_servo_tester.html`. `cad/viewer.py` fills in the meshes.
