"""Opens the real main screen, without a display, and goes through a boot, a drive, its recap and driving off again."""
import os, sys, time, tempfile
os.environ.update(BIG="1", SCALE="1.0", OFFSCREEN="1")
import raylib_nb as rl
from types import SimpleNamespace as NS
from unittest import mock
from openpilot.common.prefix import OpenpilotPrefix
with OpenpilotPrefix():
  rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_HIDDEN)
  from openpilot.system.ui.lib.application import gui_app
  from openpilot.selfdrive.ui.ui_state import ui_state, device
  gui_app.init_window("p", fps=20)
  from openpilot.selfdrive.ui.sunnypilot.layouts import boot_intro
  from openpilot.selfdrive.ui.layouts import main as M
  from openpilot.selfdrive.ui.body.layouts.onroad import BodyLayout
  M.OnboardingWindow=lambda: NS(completed=True)
  real=boot_intro.time.monotonic; boot_intro.time=NS(monotonic=lambda: 40.0)
  T=[100.0]; vars(rl)["get_time"]=lambda: T[0]; vars(rl)["get_frame_time"]=lambda: .05
  main=M.MainLayout(); mem=ui_state.drive_memory; mem._path=tempfile.mktemp()
  it=gui_app.render()
  top=lambda: type(gui_app.get_active_widget()).__name__
  def run(sec):
    for _ in range(int(sec*20)): next(it); T[0]+=.05
  assert top()=="BootIntro", top(); run(2); assert top()=="BootIntro"; run(5); assert top()=="MainLayout", top(); print("boot intro comes and goes")
  from openpilot.selfdrive.ui.sunnypilot.layouts.parked_screens import show_boot_intro
  boot_intro.time=NS(monotonic=lambda: 4000.0); show_boot_intro(); assert top()=="MainLayout"; print("not after a restart of the interface")
  # a drive: fed to the memory straight, the screen sees started/ignition
  sm=ui_state.sm
  class LiveSM:
    def __getitem__(s,k): return NS(vEgo=20.,vEgoCluster=20.,aEgo=0.) if k=="carState" else sm[k]
    valid=dict.fromkeys(sm.data,False); recv_time=sm.recv_time; logMonoTime=sm.logMonoTime
  now=real()
  def drive():
    st=NS(sm=LiveSM(),started=True,ignition=True,params=ui_state.params,status=NS(value="engaged"),received_since_started=lambda _:True)
    for i in range(601): mem.update(st, now-601+i)
    st.started=st.ignition=False; mem.update(st, now); assert not mem.failed
  drive(); main._current_mode=M.MainState.SETTINGS; run(.2); assert top()=="MainLayout"; main._current_mode=M.MainState.HOME; print("not over settings")
  run(.2); assert top()=="DriveRecap", top(); assert device.interactive_timeout==60; run(12); assert top()=="DriveRecap"; print("recap up, page", gui_app.get_active_widget()._page)
  ui_state.ignition=True; run(.1); assert top()=="MainLayout"; assert device.interactive_timeout!=60; ui_state.ignition=False; run(1); assert top()=="MainLayout"; print("closes when the car goes on, shown once")
  drive(); run(.2); assert top()=="DriveRecap"; device._awake=False; run(.1); assert top()=="MainLayout"; device._awake=True; print("closes when the screen goes dark")
  drive()
  from openpilot.selfdrive.ui.sunnypilot.layouts.drive_recap import DriveRecap
  with mock.patch.object(DriveRecap,"_draw",side_effect=RuntimeError("test")): run(.3); assert top()=="MainLayout"
  print("a broken recap closes"); 
  h=main._home_layout
  with mock.patch.object(type(h._scene),"draw_background",side_effect=RuntimeError("test")): run(.1)
  assert h._scene is None; run(.2); print("a broken scene leaves the stock home")
sys.stdout.flush(); os._exit(0)
