// The runner supplies exact source method definitions in temporary .inc files.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <deque>

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); std::exit(1); } } while (false)
#define NP_PROFILER_AUTO_BLOCK_DEFINE(label) ((void)0)
#define DEBUG_WARNING(condition, message) ((void)0)
#define UNREF(value) ((void)(value))

struct Vector {
    float distance = 0;
    static Vector const zero;
    Vector &operator+=(Vector const &other) { distance += other.distance; return *this; }
};
Vector const Vector::zero{};
struct Quaternion {
    static Quaternion const identity;
    Quaternion operator*(Quaternion const &) const { return {}; }
};
Quaternion const Quaternion::identity{};

struct SkeletalAnimation {
    virtual ~SkeletalAnimation() = default;
    virtual bool alterSingleCycle(float, SkeletalAnimation *&, float &) = 0;
    virtual void startNewCycle() = 0;
    // Common keyframe state. At one frame per second, frame deltas also represent time.
    float m_currentCycleTime = 0, m_cyclePeriod = 0.5f;
    float m_currentFrameNumber = 0, m_previousFrameNumber = 0;
    float m_frameCount = 0.5f, m_playbackFramesPerSecond = 1.0f;
    int updates = 0, loops = 0, stops = 0, references = 1;
    void fetch() { ++references; }
    void release() { --references; CHECK(references >= 0); }
    void setStateStoppedNormal(int) { ++stops; }
    void getScaledLocomotion(Quaternion &rotation, Vector &translation) {
        rotation = Quaternion::identity;
        translation.distance = m_currentFrameNumber - m_previousFrameNumber;
    }
};

struct KeyframeSkeletalAnimation : SkeletalAnimation {
    bool alterSingleCycle(float, SkeletalAnimation *&, float &) override;
    void startNewCycle() override;
};
struct CompressedKeyframeAnimation : SkeletalAnimation {
    bool alterSingleCycle(float, SkeletalAnimation *&, float &) override;
    void startNewCycle() override;
};
#include "KeyframeSkeletalAnimation.inc"
#include "CompressedKeyframeAnimation.inc"

template<class Keyframe>
struct Clip final : Keyframe {
    explicit Clip(float period = 0.5f) { this->m_cyclePeriod = this->m_frameCount = period; }
    bool alterSingleCycle(float dt, SkeletalAnimation *&replacement, float &remaining) override {
        ++this->updates;
        return Keyframe::alterSingleCycle(dt, replacement, remaining);
    }
    void startNewCycle() override { ++this->loops; Keyframe::startNewCycle(); }
};

struct BadReplacement final : SkeletalAnimation {
    SkeletalAnimation *other = nullptr;
    bool alterSingleCycle(float, SkeletalAnimation *&replacement, float &remaining) override {
        ++updates;
        replacement = other;
        remaining = 0;
        return false;
    }
    void startNewCycle() override { CHECK(false); }
};

struct BadRemainder final : SkeletalAnimation {
    bool alterSingleCycle(float dt, SkeletalAnimation *&, float &remaining) override {
        ++updates;
        remaining = dt;
        return true;
    }
    void startNewCycle() override { ++loops; }
};

struct Controller {
    int messages = 0;
    int getChannel() const { return 0; }
    void emitAnimationMessages(SkeletalAnimation &) { ++messages; }
};

struct TrackState {
    Quaternion m_locomotionRotation;
    Vector m_locomotionTranslation;
    bool m_loop = true;
    SkeletalAnimation *m_currentAnimation = nullptr;
    std::deque<SkeletalAnimation *> m_queue;
    Controller m_controller;
    int transitions = 0, idleCalls = 0;
    void postEnterIdleHook() { ++idleCalls; }
    void transitionToNextQueueEntry() {
        ++transitions;
        if (m_currentAnimation) m_currentAnimation->release();
        if (m_queue.empty()) {
            m_currentAnimation = nullptr;
            postEnterIdleHook();
        } else {
            m_currentAnimation = m_queue.front();
            m_queue.pop_front();
        }
    }
};

namespace original {
struct TrackAnimationController { struct Track : TrackState { void alter(float, bool); }; };
#include "original.inc"
}
namespace candidate {
struct TrackAnimationController { struct Track : TrackState { void alter(float, bool); }; };
#include "candidate.inc"
}
using Old = original::TrackAnimationController::Track;
using New = candidate::TrackAnimationController::Track;

template<class Track, class Keyframe>
int playback(int fps) {
    Track track;
    Clip<Keyframe> clip;
    track.m_currentAnimation = &clip;
    const int frames = fps ? fps*10 : 1800;
    const int mixed[] = {60, 144, 240, 360, 201, 199, 200, 120};
    for (int i = 0; i < frames; ++i) {
        const int hz = fps ? fps : mixed[i % 8];
        track.alter(1.0f / static_cast<float>(hz), true);
        CHECK(track.m_currentAnimation == &clip && clip.updates == i+1);
        CHECK(clip.m_currentCycleTime >= 0 && clip.m_currentCycleTime <= clip.m_cyclePeriod);
        CHECK(track.m_locomotionTranslation.distance >= 0);
    }
    CHECK(track.m_controller.messages == frames && !clip.stops && !track.transitions);
    if (!clip.loops) CHECK(clip.m_currentCycleTime == clip.m_cyclePeriod);
    return clip.loops;
}

template<class Track, class Keyframe>
void edgeCases(bool patched) {
    // Exactly at the boundary and a paused frame consume everything.
    Track track;
    Clip<Keyframe> clip;
    track.m_currentAnimation = &clip;
    track.alter(0.5f, false);
    track.alter(0.0f, false);
    CHECK(clip.loops == 0 && clip.m_currentCycleTime == 0.5f);
    CHECK(track.m_controller.messages == 0 && track.m_locomotionTranslation.distance == 0);
    track.alter(0.001f, true);
    CHECK(clip.loops == (patched ? 1 : 0) && clip.updates == 3);
    CHECK(clip.m_currentCycleTime == (patched ? 0.0f : 0.5f));
    track.alter(0.016f, true);
    CHECK(clip.loops == 1);
    CHECK(clip.m_currentCycleTime == (patched ? 0.016f : 0.0f));

    // Smallest representable overflow at this clip's half-second boundary.
    Track rounding;
    Clip<Keyframe> endpoint;
    rounding.m_currentAnimation = &endpoint;
    rounding.alter(std::nextafter(0.5f,1.0f), false);
    CHECK(endpoint.loops == (patched ? 1 : 0));

    // Real keyframe code deliberately consumes every tick for a single-frame clip.
    Track single;
    Clip<Keyframe> still(0.0f);
    single.m_currentAnimation = &still;
    for (int i=0; i<200; ++i) single.alter(1.0f/240.0f, true);
    CHECK(still.updates == 200 && still.loops == 0 && still.stops == 0);
    CHECK(single.m_locomotionTranslation.distance == 0.0f);

    // One-shot should leave the track once, even on a tiny positive remainder.
    Track oneShot;
    Clip<Keyframe> action;
    oneShot.m_currentAnimation = &action;
    oneShot.m_loop = false;
    oneShot.alter(0.5f, true);
    CHECK(!action.stops && oneShot.m_currentAnimation == &action);
    oneShot.alter(0.003f, true);
    CHECK((oneShot.m_currentAnimation == nullptr) == patched);
    if (!patched) oneShot.alter(0.010f, true);
    CHECK(!oneShot.m_currentAnimation && oneShot.idleCalls > 0);
    CHECK(oneShot.transitions == 1 && action.stops == 1 && action.references == 0);
    CHECK(action.loops == 0);

    // A queued clip must get the unapplied remainder in the same update.
    Track queue;
    Clip<Keyframe> first, second;
    queue.m_currentAnimation = &first;
    queue.m_queue.push_back(&second);
    float const step = 1.0f / 1024;
    queue.alter(0.5f-step, true);
    CHECK(!queue.transitions && second.updates == 0);
    queue.alter(3*step, true);
    CHECK((queue.m_currentAnimation == &second) == patched);
    if (!patched) {
        CHECK(!queue.transitions && second.updates == 0);
        queue.alter(0.020f, true);
    }
    CHECK(first.stops == 1 && first.loops == 0 && first.references == 0);
    CHECK(queue.transitions == 1 && queue.m_queue.empty() && second.updates == 1);
    CHECK(std::fabs(second.m_currentCycleTime - (patched ? 2*step : 0.020f)) < 0.000001f);
    CHECK(queue.m_locomotionTranslation.distance == (patched ? 3*step : second.m_currentCycleTime));
}

template<class Track>
void badData(bool patched) {
    Track track;
    BadReplacement a, b;
    a.other = &b;
    b.other = &a;
    track.m_currentAnimation = &a;
    // No progress. The source do/while allows the initial pass and four retries.
    track.alter(0.002f, false);
    CHECK(a.updates == 3 && b.updates == 2 && track.m_currentAnimation == &b);
    CHECK(a.stops+b.stops == 5 && track.m_controller.messages == 0);

    // A faulty clip gives back all elapsed time. Test both paths through the new gate.
    Track looping;
    BadRemainder stuck;
    looping.m_currentAnimation = &stuck;
    looping.alter(0.002f, false);
    CHECK(stuck.updates == 1 && stuck.loops == (patched ? 1 : 0));
    Track queued;
    BadRemainder entries[8];
    queued.m_currentAnimation = &entries[0];
    for (int i=1; i<8; ++i) queued.m_queue.push_back(&entries[i]);
    queued.alter(0.002f, true);
    CHECK(queued.m_controller.messages == (patched ? 5 : 1));
    CHECK(queued.transitions == (patched ? 5 : 0));
    CHECK(queued.m_currentAnimation == &entries[patched ? 5 : 0]);
}

template<class Keyframe>
void test(char const *name) {
    std::printf("%s (10 seconds)        FPS   old cycles  new cycles\n",name);
    for (int fps : {60, 120, 144, 165, 199, 200, 201, 240, 360, 0}) {
        int before = playback<Old,Keyframe>(fps);
        int after = playback<New,Keyframe>(fps);
        if (fps) {
            std::printf("%29d%13d%12d\n",fps,before,after);
            CHECK(after >= 19 && after <= 20);
            if (fps > 200) CHECK(before == 0);
            if (fps < 200) CHECK(before >= 18 && before <= 20);
        } else {
            std::printf("Mixed 1800 ticks %12s%13d%12d\n","mixed",before,after);
            CHECK(after >= before && before > 1);
        }
    }
    edgeCases<Old,Keyframe>(false);
    edgeCases<New,Keyframe>(true);
    std::puts("PASS exact zero, pause, sub-5ms, stop, single-frame and queued overflow");
}

int main() {
    std::printf("MSVC %d, %d-bit\n", _MSC_VER, int(sizeof(void*) * 8));
    test<KeyframeSkeletalAnimation>("Keyframe");
    test<CompressedKeyframeAnimation>("Compressed");
    badData<Old>(false);
    badData<New>(true);
    std::puts("PASS replacement and non-consuming clip loops are bounded at five calls or fewer");
}
