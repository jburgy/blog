"""Web worker half of fun/nbody.html: runs numpy and matplotlib off the main thread."""

from pyscript import sync  # ty: ignore[import-not-found]

from nbody_demo import animate, integrate  # ty: ignore[import-not-found]

sync.set_status("integrating\u2026")
xs = integrate()
sync.set_status("drawing\u2026")
sync.show(animate(xs))
sync.set_status(f"{len(xs):,} steps")
