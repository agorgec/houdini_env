import os
import hou
from hutil.Qt import QtCore, QtWidgets, QtUiTools

project_path = os.environ.get("PROJECT_PATH")

if project_path:
    hou.putenv("PROJECT_PATH", project_path)
    # Register it so $PROJECT_PATH works in parameter fields
    hou.hscript(f"set -g PROJECT_PATH = \"{project_path}\"")

    print(f"PROJECT_PATH set to: {project_path}")
else:
    print("PROJECT_PATH not found in environment!")

shot_path = os.environ.get("SHOT_PATH")
if shot_path:
    hou.putenv("SHOT_PATH", shot_path)
    # Register it so $PROJECT_PATH works in parameter fields
    hou.hscript(f"set -g SHOT_PATH = \"{shot_path}\"")

    print(f"SHOT_PATH set to: {shot_path}")
else:
    print("SHOT_PATH not found in environment!")

shot = os.environ.get("SHOT")
if shot:
    hou.putenv("SHOT", shot)
    # Register it so $PROJECT_PATH works in parameter fields
    hou.hscript(f"set -g SHOT = \"{shot}\"")

    print(f"SHOT set to: {shot}")
else:
    print("SHOT not found in environment!")

