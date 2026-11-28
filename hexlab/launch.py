"""Default to the original register workspace; file editor is also available."""
import sys

def smoke():
    import tkinter as tk
    from .register_lab import RegisterLab
    from .app import main as file_main
    root = tk.Tk()
    root.withdraw()
    lab = RegisterLab(root)
    try:
        lab.model.load(bytes(range(256)))
        lab.model.set_baseline()
        lab.model.edit(0x5D, 1)
        lab.render()
        root.update_idletasks()
        assert lab.model.export(True)[0x5D] == 1
        assert lab.model.export()[0x5D] == 0x5D
        assert "TKG" not in root.title()
        assert lab.worker is None
    finally:
        root.after_cancel(lab.pump_id)
        root.after_cancel(lab.tick_id)
        root.destroy()
    return file_main(["--smoke-test"])

def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args == ["--smoke-test"]:
        return smoke()
    if args and args[0] == "--file-editor":
        from .app import main as file_main
        return file_main(args[1:])
    if args and args[0] != "--register-lab":
        from .app import main as file_main
        return file_main(args)
    import tkinter as tk
    from .register_lab import RegisterLab
    root = tk.Tk()
    RegisterLab(root)
    root.mainloop()
    return 0
