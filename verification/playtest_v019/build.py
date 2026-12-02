from pathlib import Path
import subprocess,hashlib,json
ROOT=Path(__file__).resolve().parents[2]
cmd=['verilator','--cc','--exe','--build','-j','2','--assert','-Wno-fatal','--top-module','as_play_top','-Irtl',
 '--Mdir','build/playtest_v019/obj','+define+ASSET_ROOT="assets/"',
 '-CFLAGS','-O3','rtl/as_turn.v','rtl/as_enemies.v','rtl/as_game.v','rtl/as_world.v','rtl/as_material.v','rtl/as_banked_memory.v','rtl/as_level_geometry.v',
 'verification/playtest_v019/as_play_top.sv',str(ROOT/'verification/playtest_v019/play_server.cpp')]
(ROOT/'build/playtest_v019').mkdir(parents=True,exist_ok=True)
with (ROOT/'build/playtest_v019/build.log').open('w') as f:subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)

inputs=[ROOT/n for n in ["rtl/as_turn.v","rtl/as_enemies.v","rtl/as_game.v","rtl/as_world.v","rtl/as_material.v","rtl/as_banked_memory.v","rtl/as_config.vh","rtl/as_level_layout.vh","rtl/as_level_geometry.v","rtl/as_mission_config.vh","verification/playtest_v019/as_play_top.sv","verification/playtest_v019/play_server.cpp"] if (ROOT/n).exists()]
report={"version":"0.19","passed":True,"command":cmd,"source_sha256":{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},"binary_sha256":hashlib.sha256((ROOT/"build/playtest_v019/obj/Vas_play_top").read_bytes()).hexdigest()}
(ROOT/"build/playtest_v019/compiled_manifest.json").write_text(json.dumps(report,indent=2)+"\n")
print("PLAYTEST_NATIVE_BUILD_PASS",flush=True)
