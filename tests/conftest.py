"""
pytest configuration for quality-caliber-bridge
Prevents site-packages src package from shadowing project src.
"""
import sys
import os

# Before any other imports, put our project src FIRST
project_root = 'C:/Users/intel/Desktop/Auto/XUNHUAN-MED-CCAUTORESEARCH2/projects/round_003_20260515_152313/quality-caliber-bridge'
src_dir = project_root + '/src'

# Remove all XUNHUAN paths
sys.path = [s for s in sys.path if 'XUNHUAN' not in s]

# Insert our paths at front
sys.path.insert(0, src_dir)
sys.path.insert(1, project_root)

# Now add back only essential stdlib and site-packages paths
python_dir = 'C:/Users/intel/AppData/Local/Programs/Python/Python310'
site_dir = python_dir + '/lib/site-packages'

# Add stdlib
sys.path.append(python_dir + '/python310.zip')
sys.path.append(python_dir + '/DLLs')
sys.path.append(python_dir + '/lib')

# Add site-packages items except conflicting 'src' and pytest-asyncio (causes deprecation)
import os
skip_prefixes = ('src', 'pytest_asyncio', '_pytest', 'pytest')
for item in sorted(os.listdir(site_dir)):
    if any(item.startswith(p) for p in skip_prefixes):
        continue
    item_path = os.path.join(site_dir, item)
    if os.path.isdir(item_path) and item_path not in sys.path:
        sys.path.append(item_path)