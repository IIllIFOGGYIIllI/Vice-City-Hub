"""Stage the licensed, pinned GTADB post-release day tile pyramid locally."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REVISION = "3e7fac70f7cfef612d5958ba2253133e60095e26"
REPO = "https://github.com/rolux/gtadb.org.git"
SOURCE = "maps/tiles/6/day"
EXPECTED = [12,30,99,374,1496,5829,23182]

def run(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, timeout=600)

def stage(dist):
    dest = Path(dist).resolve() / "tiles" / "game"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        run("git","init","-q",cwd=root)
        run("git","remote","add","origin",REPO,cwd=root)
        run("git","sparse-checkout","init","--no-cone",cwd=root)
        run("git","sparse-checkout","set","--no-cone","/"+SOURCE+"/","/LICENSE-DATA",cwd=root)
        run("git","fetch","--depth=1","--filter=blob:none","origin",REVISION,cwd=root)
        run("git","checkout","--detach","FETCH_HEAD",cwd=root)
        src = root / SOURCE
        levels = [[] for _ in EXPECTED]
        for f in src.rglob("*.jpg"):
            m = re.fullmatch(r"(\d+),(\d+),(\d+)\.jpg",f.name)
            if not m:
                raise ValueError("Unexpected tile name: "+str(f))
            z,y,x = map(int,m.groups())
            if not 0 <= z <= 6 or f.parent.name != str(z) or not (0<=x<4*2**z and 0<=y<4*2**z):
                raise ValueError("Tile outside expected pyramid: "+str(f))
            with f.open("rb") as handle:
                if handle.read(2) != b"\xff\xd8":
                    raise ValueError("Invalid JPEG: "+str(f))
            levels[z].append(y*(4*2**z)+x)
        if [len(set(v)) for v in levels] != EXPECTED:
            raise ValueError("Incomplete pinned tile pyramid: "+str([len(v) for v in levels]))
        dest.mkdir(parents=True,exist_ok=True)
        shutil.copytree(src,dest,dirs_exist_ok=True)
        shutil.copy2(root/"LICENSE-DATA",dest/"LICENSE-DATA.txt")
        (dest/"manifest.json").write_text(json.dumps({"schema":1,"revision":REVISION,"tileSize":256,"maxZoom":6,"background":"#2f90b0","levels":[sorted(v) for v in levels]},separators=(",",":")),encoding="utf-8")
        print(f"Staged {sum(EXPECTED):,} GTADB game-map tiles; source {REVISION}")
if __name__ == "__main__":
    stage(sys.argv[1])
