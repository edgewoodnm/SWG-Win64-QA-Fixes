@echo off
setlocal
rem Build from an x64 Visual Studio developer prompt in an empty scratch folder.
rem Pass the path to a matching client source tree. Output stays in this folder.
if "%~1"=="" (
    echo Usage: build_gl12_face_test.cmd "path to client source root"
    exit /b 2
)
set "emu=%~f1\src\engine\client\application\Direct3d12\src\win32"
set "dxc=%~f1\deps_x64\dxc\inc"
if not exist "%emu%\D3d9Emu.h" (
    echo Missing the native Direct3D 12 renderer in the selected client tree.
    exit /b 2
)
if not exist "%dxc%\dxcapi.h" (
    echo Missing DirectX Shader Compiler headers under deps_x64\dxc\inc.
    exit /b 2
)
cl /nologo /EHsc /O2 /std:c++17 /MP /D_CRT_SECURE_NO_WARNINGS /I"%dxc%" /I"%emu%" ^
    "%~dp0gl12_face_test.cpp" "%emu%\D3d9EmuDevice.cpp" "%emu%\D3d9EmuResources.cpp" ^
    "%emu%\D3d9EmuD3dx.cpp" "%emu%\D3d9EmuConvert.cpp" "%emu%\D3d9EmuShader.cpp" ^
    /Fe:gl12_face_test.exe user32.lib gdi32.lib ole32.lib oleaut32.lib dxguid.lib
exit /b %errorlevel%
