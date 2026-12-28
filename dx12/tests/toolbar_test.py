"""Compile the patched binding in isolation against present and absent UI controls."""
import argparse
from pathlib import Path
import subprocess
import tempfile


PAGE = "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptUi.cpp"
HARNESS = r'''
#include <cstring>
#include <cstdlib>
enum { TUICheckbox };
struct UICheckbox {};
namespace CuiPreferences { enum { setShowToolbarCooldownTimer, getShowToolbarCooldownTimer }; }
namespace SwgCuiOptBase { enum { getFalse }; }
UICheckbox previous, timer;
bool present;
int lookups, registrations;

UICheckbox *getCodeDataObject(int type, UICheckbox *&out, const char *key, bool optional=false) {
    ++lookups;
    if (type != TUICheckbox || std::strcmp(key, "checkShowToolbarCommandCooldownTimer"))
        std::abort();
    // A miss can leave the previous checkbox in the reference argument.
    if (!present) {
        if (!optional) std::abort();
        return nullptr;
    }
    out = &timer;
    return out;
}
void registerCheckbox(UICheckbox &box, int setter, int getter, int initial) {
    if (&box != &timer || setter != CuiPreferences::setShowToolbarCooldownTimer ||
        getter != CuiPreferences::getShowToolbarCooldownTimer || initial != SwgCuiOptBase::getFalse)
        std::abort();
    ++registrations;
}
void bindTimer() {
    UICheckbox *checkbox = &previous;
    /* BINDING */
}
int main() {
    for (int i = 0; i < 4; ++i) {
        lookups = registrations = 0;
        present = i % 2 != 0;
        bindTimer();
        if (lookups != 1 || registrations != int(present)) return 1;
    }
    return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Patched client-tools checkout")
    args = parser.parse_args()
    code = (args.checkout / PAGE).read_text(encoding="latin1")
    start = code.index(";", code.index("CuiPreferences::setUseDoubleToolbar")) + 1
    end = code.rindex("\n", start, code.index('"checkLocationDisplay"', start))
    binding = code[start:end].strip()
    if binding.count('"checkShowToolbarCommandCooldownTimer"') != 1:
        raise ValueError("Unexpected source layout. Review the extracted binding.")
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "toolbar_test.cpp"
        path.write_text(HARNESS.replace("/* BINDING */", binding), encoding="utf-8")
        subprocess.run(["cl", "/nologo", "/EHsc", "/std:c++17", "/W4", "/WX",
                        "/MT", path.name], cwd=d, check=True)
        subprocess.run([path.with_suffix(".exe")], cwd=d, check=True)
    print("PASS optional toolbar binding with and without the timer")


if __name__ == "__main__":
    main()
