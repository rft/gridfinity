from build123d import Box, export_stl
from ocp_vscode import show

part = Box(50, 50, 1)
show(part)

export_stl(part, "calibration_square.stl")
