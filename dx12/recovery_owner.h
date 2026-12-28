// Include once in SetupSharedFoundation. The crash handler only reads state.
// Keep this handle for the process lifetime, including fatal shutdown.
// The kernel releases exclusive access even after an abnormal termination.
namespace
{
    HANDLE volatile recoveryFile = INVALID_HANDLE_VALUE;
}

bool sourceClientRecoveryOwner()
{
    return recoveryFile != INVALID_HANDLE_VALUE;
}

void sourceClientClaimRecovery()
{
    if (!sourceClientRecoveryOwner())
        recoveryFile = CreateFileA("x64_graphics_recovery.lock", GENERIC_READ | GENERIC_WRITE,
            0, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
}
