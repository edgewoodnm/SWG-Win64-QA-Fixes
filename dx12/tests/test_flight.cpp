#include <cstdlib>
#include <limits>
#include <initializer_list>
#include <cstdio>
#include "flight_step.h"

static void require(bool condition)
{
    if (!condition)
        std::abort();
}

int main()
{
    for (int rate : {30, 60, 120, 144, 200, 240, 360, 500})
    {
        for (int frame = 0; frame < 10 * rate; ++frame)
        {
            float const dt = 1.f / rate + ((frame & 1) ? .00025f : -.00025f);
            float const tick = .001f * static_cast<unsigned>(1000.f * dt);
            require(pilotMotionStep(tick, dt, true) == dt);
            require(pilotMotionStep(tick, dt, false) == tick);
            require(pilotMotionStep(tick + .002f, dt, true) == tick + .002f);
        }
    }
    require(pilotMotionStep(.1f, .1005f, true) == .1f);
    require(pilotMotionStep(0.f, .0009f, true) == 0.f);
    require(pilotMotionStep(.004f, std::numeric_limits<float>::quiet_NaN(), true) == .004f);
    std::puts("PASS. Flight timing at 30 to 500 FPS and fallback cases.");
}
