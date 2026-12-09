#!/usr/bin/env python3
"""Changes to libretro's Dolphin for ArmPlay's iPhone app, which has no JIT (Apple doesn't allow it in App Store apps).
usage: apply.py <dolphin source folder>. Every change must find its place, or the build stops (so an upstream change is noticed)."""
import sys, pathlib
root = pathlib.Path(sys.argv[1]) / "Source/Core"

def edit(rel, old, new):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        sys.exit(f"patch failed: {rel}: the text to change isn't there any more")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print("patched", rel)

# 1. vertex loading: the ARM64 JIT loader writes machine code into executable memory, which an iPhone app doesn't get. Use the plain C++ one.
edit("VideoCommon/VertexLoaderBase.cpp",
     "#elif defined(_M_ARM_64)\n  native_loader = std::make_unique<VertexLoaderARM64>(vtx_desc, vtx_attr);\n#endif",
     "#elif defined(_M_ARM_64) && !defined(IPHONEOS)\n  native_loader = std::make_unique<VertexLoaderARM64>(vtx_desc, vtx_attr);\n#endif")

# 2. executable memory: when the frontend and the system give none, plain read/write memory instead of a panic and a null pointer.
#    Only code that never runs what it writes may use it (the cached interpreter's list of calls); no JIT is selected anywhere.
edit("Common/MemoryUtil.cpp",
     "  void* ptr = mmap(nullptr, size, map_prot, map_flags, -1, 0);\n  if (ptr == MAP_FAILED)\n    ptr = nullptr;\n#endif\n",
     "  void* ptr = mmap(nullptr, size, map_prot, map_flags, -1, 0);\n  if (ptr == MAP_FAILED)\n    ptr = nullptr;\n#if defined(IPHONEOS)\n  if (ptr == nullptr)          // ArmPlay: no JIT on iOS: data only\n  {\n    ptr = mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0);\n    if (ptr == MAP_FAILED)\n      ptr = nullptr;\n  }\n#endif\n#endif\n")
