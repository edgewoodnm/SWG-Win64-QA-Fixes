// Old Flurry | D3D9 face texture readback regression test
//
// Build in an x64 Visual Studio developer prompt. Set SWG_SRC to the root of
// SWG-Source/client-tools with its original SurfaceCopy.h and TextureCompression.h.
// cl /nologo /EHsc /O2 /std:c++17 /I"%SWG_SRC%\src\engine\client\application\Direct3d9\src\win32" face_public.cpp d3d9.lib user32.lib
//
// face_public           Original system-memory texture mip chain
// face_public --plain   Reusable offscreen system-memory surface per mip
// Exit 0 = every pixel matched, 1 = API or pixel failure, 2 = invalid arguments.
// Uses synthetic colors only. No game assets, D3DX, server or login required.
// This checks readback and conversion, not the face shaders or character preview.

#define NOMINMAX
#include <windows.h>
#include <wrl/client.h>
#include <cstdio>
#include <cstring>
#include "SurfaceCopy.h"

namespace {
using Microsoft::WRL::ComPtr;
using Surface = ComPtr<IDirect3DSurface9>;
using Texture = ComPtr<IDirect3DTexture9>;
constexpr UINT edge = 512;
constexpr UINT mipCount = 4;
constexpr UINT rounds = 3;
constexpr D3DFORMAT format = D3DFMT_X8R8G8B8;

struct ApiError {};
void check(HRESULT hr, const char *call)
{
    if (hr != S_OK) {
        std::printf("FAIL %s returned 0x%08lX\n", call, static_cast<unsigned long>(hr));
        throw ApiError{};
    }
}
#define CHECK(call) check((call), #call)

// Different colors on every reuse make a stale but nonblack readback detectable.
struct Pattern {
    DWORD base, corner;
    LONG width, height;
};

struct Result {
    unsigned failed = 0;
    unsigned badPixels = 0;
    UINT firstRound = 0;
    LONG x = 0, y = 0;
    DWORD expected = 0, actual = 0;

    void compare(IDirect3DSurface9 *surface, const Pattern &p, UINT round, DWORD mask)
    {
        D3DLOCKED_RECT data{};
        CHECK(surface->LockRect(&data, nullptr, D3DLOCK_READONLY));
        unsigned before = badPixels;
        for (LONG row = 0; row < p.height; ++row) {
            const auto bytes = static_cast<const BYTE *>(data.pBits) + row * data.Pitch;
            const auto pixels = reinterpret_cast<const DWORD *>(bytes);
            for (LONG col = 0; col < p.width; ++col) {
                bool corner = col < p.width / 2 && row < p.height / 2;
                DWORD want = (corner ? p.corner : p.base) & mask;
                DWORD got = pixels[col] & mask;
                if (got == want) continue;
                if (badPixels == 0) {
                    firstRound = round;
                    x = col;
                    y = row;
                    expected = want;
                    actual = got;
                }
                ++badPixels;
            }
        }
        CHECK(surface->UnlockRect());
        if (before != badPixels) ++failed;
    }

    void report(const char *stage) const
    {
        if (failed)
            std::printf("  %s failed %u/%u, mismatched pixels=%u, first round=%u xy=(%ld,%ld) expected=%08lX actual=%08lX\n",
                stage, failed, rounds, badPixels, firstRound, x, y, expected, actual);
    }
};

struct Case {
    Result staging, managed;
    UINT passed = 0;
};

void exercise(IDirect3DDevice9 *device, IDirect3DSurface9 *primary, IDirect3DSurface9 *rt,
              IDirect3DSurface9 *system, const Pattern &p, UINT round, Case &test)
{
    Texture face;
    Surface dest;
    CHECK(device->CreateTexture(p.width, p.height, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &face, nullptr));
    CHECK(face->GetSurfaceLevel(0, &dest));

    D3DRECT corner{0, 0, p.width / 2, p.height / 2};
    CHECK(device->BeginScene());
    CHECK(device->SetRenderTarget(0, rt));
    CHECK(device->Clear(0, nullptr, D3DCLEAR_TARGET, p.base, 1, 0));
    CHECK(device->Clear(1, &corner, D3DCLEAR_TARGET, p.corner, 1, 0));
    CHECK(device->EndScene());

    // The system surface matches the entire render target. Only the copy is cropped.
    RECT rect{0, 0, p.width, p.height};
    CHECK(device->GetRenderTargetData(rt, system));
    CHECK(SurfaceCopy::copy(dest.Get(), &rect, system, &rect));
    CHECK(device->SetRenderTarget(0, primary));

    unsigned before = test.staging.failed + test.managed.failed;
    test.staging.compare(system, p, round, 0x00ffffffu); // X channel is unspecified
    test.managed.compare(dest.Get(), p, round, 0xffffffffu); // require opaque alpha
    if (before == test.staging.failed + test.managed.failed) ++test.passed;
}

int run(HWND window, bool plain)
{
    ComPtr<IDirect3D9> api;
    api.Attach(Direct3DCreate9(D3D_SDK_VERSION));
    if (!api) check(E_FAIL, "Direct3DCreate9");
    D3DADAPTER_IDENTIFIER9 adapter{};
    CHECK(api->GetAdapterIdentifier(0, 0, &adapter));
    std::printf("Adapter=%s vendor=%04X device=%04X driver=%s mode=%s\n",
        adapter.Description, adapter.VendorId, adapter.DeviceId, adapter.Driver,
        plain ? "plain" : "original");
    D3DPRESENT_PARAMETERS pp{};
    pp.Windowed = TRUE;
    pp.hDeviceWindow = window;
    pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    ComPtr<IDirect3DDevice9> device;
    CHECK(api->CreateDevice(0, D3DDEVTYPE_HAL, window, D3DCREATE_HARDWARE_VERTEXPROCESSING, &pp, &device));

    Texture renderTexture, systemTexture;
    CHECK(device->CreateTexture(edge, edge, 0, D3DUSAGE_RENDERTARGET, format, D3DPOOL_DEFAULT, &renderTexture, nullptr));
    if (!plain)
        CHECK(device->CreateTexture(edge, edge, 0, 0, format, D3DPOOL_SYSTEMMEM, &systemTexture, nullptr));
    Surface primary, targets[mipCount], staging[mipCount];
    CHECK(device->GetRenderTarget(0, &primary));
    for (UINT mip = 0; mip < mipCount; ++mip) {
        CHECK(renderTexture->GetSurfaceLevel(mip, &targets[mip]));
        if (plain) {
            D3DSURFACE_DESC desc{};
            CHECK(targets[mip]->GetDesc(&desc));
            CHECK(device->CreateOffscreenPlainSurface(desc.Width, desc.Height, desc.Format,
                                                       D3DPOOL_SYSTEMMEM, &staging[mip], nullptr));
        } else {
            CHECK(systemTexture->GetSurfaceLevel(mip, &staging[mip]));
        }
    }

    Case tests[mipCount][2]{};
    for (UINT round = 1; round <= rounds; ++round) {
        for (UINT mip = 0; mip < mipCount; ++mip) {
            LONG side = edge >> mip;
            for (UINT crop = 0; crop < 2; ++crop) {
                UINT id = ((round - 1) * mipCount + mip) * 2 + crop;
                Pattern p{D3DCOLOR_XRGB(180 + id, 72, 49), D3DCOLOR_XRGB(31, 135, 100 + id),
                          side >> crop, side};
                try {
                    exercise(device.Get(), primary.Get(), targets[mip].Get(), staging[mip].Get(),
                             p, round, tests[mip][crop]);
                } catch (ApiError) {
                    std::printf("Aborted at mip=%u size=%ldx%ld round=%u\n", mip, p.width, p.height, round);
                    throw;
                }
            }
        }
    }

    UINT total = 0;
    for (UINT mip = 0; mip < mipCount; ++mip) {
        UINT side = edge >> mip;
        for (UINT crop = 0; crop < 2; ++crop) {
            const Case &test = tests[mip][crop];
            std::printf("%s mip=%u size=%ux%u passed=%u/%u\n", test.passed == rounds ? "PASS" : "FAIL",
                        mip, side >> crop, side, test.passed, rounds);
            test.staging.report("system RGB");
            test.managed.report("managed ARGB");
            total += test.passed;
        }
    }
    constexpr UINT expected = rounds * mipCount * 2;
    std::printf("Total passed=%u/%u\n", total, expected);
    return total == expected ? 0 : 1;
}
} // namespace

int main(int argc, char **argv)
{
    bool plain = argc == 2 && std::strcmp(argv[1], "--plain") == 0;
    if (argc != 1 && !plain) {
        std::puts("Usage: face_public [--plain]");
        return 2;
    }
    HWND window = CreateWindowW(L"STATIC", L"Face readback test", WS_POPUP, 0, 0, edge, edge,
                                nullptr, nullptr, GetModuleHandleW(nullptr), nullptr);
    if (!window) {
        std::printf("FAIL hidden window error=%lu\n", GetLastError());
        return 1;
    }
    int status = 1;
    try { status = run(window, plain); } catch (ApiError) {}
    DestroyWindow(window);
    return status;
}
