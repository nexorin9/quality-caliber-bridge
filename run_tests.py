#!/usr/bin/env python
"""
Clean pytest runner - removes conflicting XUNHUAN paths from sys.path
"""
import sys
import subprocess
import os

# Get this project's paths
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = script_dir
src_dir = os.path.join(project_root, "src")

# Build a clean sys.path: our paths first, then minimal stdlib + site-packages
python_dir = os.path.dirname(sys.executable)
clean_path = [
    src_dir,          # Our src directory
    project_root,     # Our project root
    '',               # Current directory
    os.path.join(python_dir, 'python310.zip'),
    os.path.join(python_dir, 'DLLs'),
    os.path.join(python_dir, 'lib'),
]

# Add site-packages but exclude ones with conflicting packages
stdlib_dir = os.path.join(python_dir, 'lib')
site_dir = os.path.join(python_dir, 'lib', 'site-packages')

for item in os.listdir(site_dir):
    item_path = os.path.join(site_dir, item)
    # Skip conflicting packages
    if item.startswith('src-') or item == 'src':
        continue
    # Add all other site-packages
    if item_path not in clean_path:
        clean_path.append(item_path)

# Set PYTHONPATH to our clean path
env = os.environ.copy()
env['PYTHONPATH'] = os.pathsep.join(clean_path[:2])  # Only src + root

# Run pytest with clean path
result = subprocess.run(
    [sys.executable, '-m', 'pytest', 'tests/test_field_mapper.py', '-v'],
    cwd=project_root,
    env=env,
    capture_output=True,
    text=True
)

print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr[:1000])

sys.exit(result.returncode)