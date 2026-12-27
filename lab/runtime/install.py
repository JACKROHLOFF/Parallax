"""install.py BUILD COPY: the installation scripts of a build in which some parts failed, copied to COPY so that what wasn't built is left out instead of ending them. Then: cmake -P COPY/cmake_install.cmake"""
import os, re, sys
build, copy = (os.path.abspath(p) for p in sys.argv[1:3])
for folder, _, files in os.walk(build):
    if "cmake_install.cmake" not in files: continue
    s = open(f"{folder}/cmake_install.cmake").read()
    s = s.replace(f'include("{build}/', f'include("{copy}/').replace(f'file(WRITE "{build}/', f'file(WRITE "{copy}/')
    s = re.sub(r'(file\(INSTALL DESTINATION "[^"]*" TYPE \w+)(?! OPTIONAL)', r"\1 OPTIONAL", s)
    to = copy + folder[len(build):]; os.makedirs(to, exist_ok=True); open(f"{to}/cmake_install.cmake", "w").write(s)
