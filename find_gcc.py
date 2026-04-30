"""
Helper script to find GCC installation
Run this to check if GCC is accessible and where it's installed
"""

import os
import shutil
import glob

print("=" * 60)
print("GCC Compiler Detection Tool")
print("=" * 60)
print()

# Check PATH
print("1. Checking PATH...")
gcc_path = shutil.which('gcc')
if gcc_path:
    print(f"   [OK] Found in PATH: {gcc_path}")
    print(f"   Full path: {os.path.abspath(gcc_path)}")
else:
    print("   [X] Not found in PATH")

print()

# Check common installation locations
print("2. Checking common installation locations...")
common_paths = [
    r"C:\mingw64\bin\gcc.exe",
    r"C:\mingw32\bin\gcc.exe",
    r"C:\msys64\mingw64\bin\gcc.exe",
    r"C:\msys64\mingw32\bin\gcc.exe",
    r"C:\TDM-GCC-64\bin\gcc.exe",
    r"C:\Program Files\mingw-w64\*\mingw64\bin\gcc.exe",
    r"C:\Program Files (x86)\mingw-w64\*\mingw64\bin\gcc.exe",
]

found_any = False
for path_pattern in common_paths:
    if '*' in path_pattern:
        matches = glob.glob(path_pattern)
        for match in matches:
            if os.path.exists(match):
                print(f"   [OK] Found: {match}")
                found_any = True
    else:
        if os.path.exists(path_pattern):
            print(f"   [OK] Found: {path_pattern}")
            found_any = True

if not found_any:
    print("   [X] No GCC found in common locations")

print()

# Check environment PATH
print("3. Current PATH environment variable:")
path_env = os.environ.get('PATH', '')
path_dirs = path_env.split(os.pathsep)
gcc_dirs = [d for d in path_dirs if 'gcc' in d.lower() or 'mingw' in d.lower() or 'msys' in d.lower()]
if gcc_dirs:
    print("   GCC-related directories in PATH:")
    for d in gcc_dirs:
        print(f"   - {d}")
        if os.path.exists(os.path.join(d, 'gcc.exe')):
            print(f"     [OK] gcc.exe found here!")
else:
    print("   [X] No GCC-related directories in PATH")

print()
print("=" * 60)
print("Instructions:")
print("=" * 60)
print("1. If GCC was found above, add its 'bin' folder to PATH")
print("2. Example: If GCC is at C:\\mingw64\\bin\\gcc.exe")
print("   Add C:\\mingw64\\bin to your system PATH")
print("3. Restart EasyDAQ after adding to PATH")
print("4. Verify with: gcc --version (in new terminal)")
print("=" * 60)

