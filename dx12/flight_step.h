// Local flight experiment. Never change shared scheduling or remote ships.
static float pilotMotionStep(float scheduled, float frame, bool localSpaceFlight)
{
    // The scheduler truncates individual frames to whole ms. A longer
    // scheduled interval can represent a missed update. Keep it intact.
    if (!localSpaceFlight || !(frame >= 0.001f && frame <= 0.100f))
        return scheduled;
    unsigned const ticks = static_cast<unsigned>(frame * 1000.0f);
    if (scheduled != 0.001f * static_cast<float>(ticks))
        return scheduled;
    return frame;
}
