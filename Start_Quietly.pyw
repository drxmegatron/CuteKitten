from prepare_assets import ensure_assets
try:
    ensure_assets()
except Exception as exc:
    from tkinter import messagebox
    messagebox.showerror("CuteKitten artwork", str(exc))
    raise SystemExit(1)
from pet import main
main()
