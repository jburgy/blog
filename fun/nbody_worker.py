"""Web worker half of fun/nbody.html: runs numpy and matplotlib off the main thread."""

import base64

from polyscript import xworker  # ty: ignore[import-not-found]

from nbody_demo import FRAME_STRIDE, frames, integrate  # ty: ignore[import-not-found]

xworker.postMessage("status:integrating\u2026")
xs = integrate()
xworker.postMessage(f"frames:{len(xs) // FRAME_STRIDE}")
for count, png in enumerate(frames(xs), 1):
    xworker.postMessage("frame:" + base64.b64encode(png).decode())
    xworker.postMessage(f"status:drawing frame {count}\u2026")
xworker.postMessage("ready")
xworker.postMessage(f"status:{len(xs):,} steps")
