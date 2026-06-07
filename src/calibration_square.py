from pathlib import Path

from build123d import Box, export_stl
from ocp_vscode import show

part = Box(50, 50, 2)
show(part)

output = Path(__file__).parent.parent / "models" / "calibration_square" / "calibration_square.stl"
export_stl(part, str(output))
