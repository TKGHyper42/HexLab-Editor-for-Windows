# Third-party notices

HexLab application source uses Python's standard library and Tkinter. Distribution of the packaged executable includes third-party runtime components, including Python, Tcl/Tk and the PyInstaller bootloader. These components retain their respective licenses and notices; the HexLab source license does not replace them.

The build uses PyInstaller, pinned in requirements-build.txt. Packaging collects available license files and dependency versions into the portable package's licenses directory. Review the resulting package against the actual bundled files before distribution; automatic collection is not a substitute for that review.

No vendor firmware, proprietary editor resources, third-party mouse configuration binaries or original device dumps are included. The register protocol interpretation is based on the original prototype's observations; no vendor endorsement or broad compatibility is claimed.
