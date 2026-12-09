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

# 3. software renderer without OpenGL: it opened a GL window just to show its picture, which fails on an iPhone, so the video
#    backend never started and the GPU thread ran on nothing. Here the window has no GL context (headless); the libretro layer
#    already hands the finished frame to the app (Video.h ShowImage -> video_cb).
edit("VideoBackends/Software/SWOGLWindow.cpp",
     "  std::unique_ptr<SWOGLWindow> window = std::unique_ptr<SWOGLWindow>(new SWOGLWindow());\n  if (!window->Initialize(wsi))",
     "  std::unique_ptr<SWOGLWindow> window = std::unique_ptr<SWOGLWindow>(new SWOGLWindow());\n#if defined(IPHONEOS)\n  return window;  // ArmPlay: no GL on iOS, frames go to the app through the libretro video callback\n#endif\n  if (!window->Initialize(wsi))")
edit("VideoBackends/Software/SWOGLWindow.cpp",
     "  return m_gl_context->IsHeadless();",
     "  return !m_gl_context || m_gl_context->IsHeadless();")
edit("VideoBackends/Software/SWGfx.cpp",
     "  GLContext* context = m_window->GetContext();\n  context->Update();",
     "  GLContext* context = m_window->GetContext();\n  if (!context)\n    return true;\n  context->Update();")
edit("VideoBackends/Software/SWGfx.cpp",
     "  GLContext* context = m_window->GetContext();\n  return {",
     "  GLContext* context = m_window->GetContext();\n  if (!context)\n    return {640, 528, 1.0f, AbstractTextureFormat::RGBA8};\n  return {")

# 4. start the video backend ourselves. Libretro Dolphin starts it (and with it the FIFO's buffer) from the frontend's
#    context_reset callback, which only comes when a hardware context was asked for. With the software renderer there is none,
#    so the buffer stayed null and the first write into it crashed (RunGpuOnCpu, fault address 0, on the phone).
edit("DolphinLibretro/Main.cpp",
     "    WindowSystemInfo wsi(WindowSystemType::Libretro, nullptr, nullptr, nullptr);\n    if (system.IsDualCoreMode())\n    {\n      Core::s_emu_thread",
     "    WindowSystemInfo wsi(WindowSystemType::Libretro, nullptr, nullptr, nullptr);\n    if (Libretro::Video::hw_render.context_type == RETRO_HW_CONTEXT_NONE)\n      Libretro::Video::ContextReset();  // ArmPlay: software renderer: no frontend context_reset will come\n    if (system.IsDualCoreMode())\n    {\n      Core::s_emu_thread")

# 5. diagnostics: every ~5 s say what the emulated CPU is doing (is the game running, stuck in a loop, or waiting for a frame?)
edit("DolphinLibretro/Main.cpp",
     "#include \"Core/PatchEngine.h\"\n",
     "#include \"Core/PatchEngine.h\"\n#include \"Core/CoreTiming.h\"\n#include \"Core/PowerPC/PowerPC.h\"\n")
edit("DolphinLibretro/Main.cpp",
     "  Libretro::Input::Update();\n\n  Core::System& system = Core::System::GetInstance();\n",
     "  Libretro::Input::Update();\n\n  Core::System& system = Core::System::GetInstance();\n"
     "  {  // ArmPlay diagnostics\n"
     "    static int armplay_n = 0;\n"
     "    if (Libretro::g_emuthread_launched && ++armplay_n % 300 == 0 && armplay_n <= 3600)\n"
     "      NOTICE_LOG_FMT(BOOT, \"ArmPlay: run #{} pc={:08x} lr={:08x} msr={:08x} ticks={} xfb={:08x}/{:08x} state={}\",\n"
     "                     armplay_n, system.GetPPCState().pc, system.GetPPCState().spr[SPR_LR], system.GetPPCState().msr.Hex,\n"
     "                     system.GetCoreTiming().GetTicks(), system.GetVideoInterface().GetXFBAddressTop(),\n"
     "                     system.GetVideoInterface().GetXFBAddressBottom(), static_cast<int>(Core::GetState(system)));\n"
     "  }\n")
