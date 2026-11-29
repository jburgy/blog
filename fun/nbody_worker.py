"""Web worker half of fun/nbody.html: runs numpy and matplotlib off the main thread."""

from polyscript import xworker  # ty: ignore[import-not-found]

from nbody_demo import animate, integrate  # ty: ignore[import-not-found]

xworker.postMessage("status:integrating\u2026")
xs = integrate()
xworker.postMessage("status:drawing\u2026")
xworker.postMessage("html:" + animate(xs))
xworker.postMessage(f"status:{len(xs):,} steps")
