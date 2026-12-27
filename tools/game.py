"""Original game files, read through a cache in work/."""
import contextlib, os, re, sys, winreg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

from cpk import Cpk
from dat import unpack


def find_game():
    roots = []
    for hive, key, value in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                             (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
        with contextlib.suppress(OSError), winreg.OpenKey(hive, key) as k:
            roots.append(winreg.QueryValueEx(k, value)[0])
    for root in roots:
        vdf = root + "/steamapps/libraryfolders.vdf"
        if not os.path.exists(vdf):
            continue
        with open(vdf, encoding="utf-8") as f:
            libraries = re.findall(r'"path"\s+"([^"]+)"', f.read())
        for lib in libraries:
            cpk = lib.replace("\\\\", "/") + "/steamapps/common/Vanquish/data/data000.cpk"
            if os.path.exists(cpk):
                return cpk
    sys.exit("Vanquish was not found in your Steam libraries.")


CPK = find_game()
SIZE = 1398792032
TOC_LEN = 397312
_state = {}


def original_toc():
    saved = "work/original_toc.bin"
    if os.path.getsize(CPK) == SIZE:
        with open(CPK, "rb") as f:
            toc = f.read(TOC_LEN)
        os.makedirs("work", exist_ok=True)
        with open(saved, "wb") as f:
            f.write(toc)
    elif not os.path.exists(saved):
        sys.exit("The game already has the translated data000.cpk. Verify the game files in Steam and build again.")
    with open(saved, "rb") as f:
        return f.read()


def archive():
    if "c" not in _state:
        _state["c"] = Cpk(CPK, original_toc())
        _state["by"] = {e[0]: e for e in _state["c"].files}
    return _state["c"]


def names():
    archive()
    return list(_state["by"])


def read(name):
    p = "work/cache/" + name.replace("/", "_")
    if not os.path.exists(p):
        archive()
        os.makedirs("work/cache", exist_ok=True)
        tmp = "%s.%d.tmp" % (p, os.getpid())
        with open(tmp, "wb") as f:
            f.write(_state["c"].read(_state["by"][name]))
        os.replace(tmp, p)
    with open(p, "rb") as f:
        return f.read()


def parts(name):
    return dict(unpack(read(name)))
