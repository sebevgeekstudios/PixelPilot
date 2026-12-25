"""Draws the real driving screen, without a display, with sample data, and makes sure none of the extras had to switch itself off."""
import os, sys, time
os.environ.update(BIG="1", SCALE="1.0", OFFSCREEN="1")
import numpy as np
import raylib_nb as rl
from openpilot.common.prefix import OpenpilotPrefix
MPH = 0.44704
with OpenpilotPrefix():
  from openpilot.common.params import Params
  p = Params()
  p.put_bool("RoadNameToggle", True, block=True); p.put_bool("TorqueBar", True, block=True)
  rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_HIDDEN)
  from openpilot.cereal import messaging, log, custom
  from openpilot.system.ui.lib.application import gui_app
  from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
  gui_app.init_window("p", fps=20)
  from openpilot.selfdrive.ui.onroad import augmented_road_view as arv
  from openpilot.selfdrive.ui.onroad.cameraview import CameraView
  from openpilot.sunnypilot.selfdrive.ui.speed_notes import Why
  print("window", gui_app.width, gui_app.height)
  lead = {}
  def scene(self, rect):
    self._calc_frame_matrix(rect)
    T = self.model_renderer._car_space_transform
    def pj(x, y, z):
      q = T @ np.array([x, y, z]); return rl.Vector2(float(q[0]/q[2]), float(q[1]/q[2]))
    hz = int(pj(1e5, 0, 0).y)
    rl.draw_rectangle_gradient_v(int(rect.x), int(rect.y), int(rect.width), hz-int(rect.y), rl.Color(70,74,82,255), rl.Color(165,165,165,255))
    rl.draw_rectangle_gradient_v(int(rect.x), hz, int(rect.width), int(rect.y+rect.height)-hz, rl.Color(95,95,97,255), rl.Color(52,52,54,255))
    for d, y in lead.get("cars", []):
      a, b = pj(d+1.52, y-.92, 1.22), pj(d+1.52, y+.92, 1.22-1.5)
      w, h = b.x-a.x, a.y-b.y
      R = rl.Rectangle
      rl.draw_rectangle_rec(R(a.x+.02*w, a.y-.12*h, .16*w, .14*h), rl.BLACK); rl.draw_rectangle_rec(R(b.x-.18*w, a.y-.12*h, .16*w, .14*h), rl.BLACK)
      rl.draw_rectangle_rounded(R(a.x+.1*w, b.y, .8*w, .55*h), .25, 8, rl.Color(190,192,196,255))
      rl.draw_rectangle_rounded(R(a.x+.16*w, b.y+.07*h, .68*w, .33*h), .2, 8, rl.Color(35,38,46,255))
      rl.draw_rectangle_rounded(R(a.x, b.y+.42*h, w, .48*h), .2, 8, rl.Color(200,202,206,255))
      for lx in (.04, .78): rl.draw_rectangle_rec(R(a.x+lx*w, b.y+.5*h, .18*w, .12*h), rl.Color(225,40,40,255))
  CameraView._render = scene
  view = arv.AugmentedRoadView()
  view._switch_stream_if_needed = lambda sm: None
  view._draw_border_orig = view._draw_border
  sm = ui_state.sm
  def fill(speed, d, long, source=0, cars=None, alert=False, limit=55):
    lead["cars"] = cars or [(d, 0.0)]
    m = {s: messaging.new_message(s) for s in ("carState","radarState","modelV2","extrinsicsCalibration","selfdriveState","longitudinalPlanSP","carControl","liveMapDataSP","selfdriveStateSP","controlsState","driverStateV2")}
    for dd in (m["driverStateV2"].driverStateV2.leftDriverData, m["driverStateV2"].driverStateV2.rightDriverData): dd.faceOrientation = [0.,0.,0.]
    cs = m["carState"].carState; cs.vEgo = cs.vEgoCluster = speed*MPH; cs.vCruise = cs.vCruiseCluster = 65*1.609
    L = m["radarState"].radarState.leadOne; L.present = True; L.dRel = d; L.yRel = 0.0; L.vRel = -1.0
    M = m["modelV2"].modelV2; xs = np.linspace(0, 13.8, 33)**2; z = np.zeros(33)
    M.position.x, M.position.y, M.position.z = xs.tolist(), z.tolist(), z.tolist()
    M.acceleration.x = z.tolist()
    M.init("laneLines", 4); M.init("roadEdges", 2)
    for i, y in enumerate((-5.4,-1.8,1.8,5.4)):
      M.laneLines[i].x, M.laneLines[i].y, M.laneLines[i].z = xs.tolist(), [y]*33, [1.22]*33
    for i, y in enumerate((-7.5,7.5)):
      M.roadEdges[i].x, M.roadEdges[i].y, M.roadEdges[i].z = xs.tolist(), [y]*33, [1.22]*33
    M.laneLineProbs = [.6,.95,.95,.6]; M.roadEdgeStds = [.6,.6]
    c = m["extrinsicsCalibration"].extrinsicsCalibration; c.calStatus = "calibrated"; c.rpyCalib = [0.,0.02,0.]; c.height = [1.22]
    s = m["selfdriveState"].selfdriveState; s.enabled = True; s.state = "enabled"
    if alert: s.alertSize = "mid"; s.alertText1 = "Take Control"; s.alertText2 = "Turn Exceeds Steering Limit"; s.alertStatus = "userPrompt"
    m["liveMapDataSP"].liveMapDataSP.roadName = "US 36"
    m["longitudinalPlanSP"].longitudinalPlanSP.speedLimit.resolver.speedLimit = limit*MPH
    for k, v in m.items():
      sm.data[k] = getattr(v.as_reader(), k); sm.seen[k] = sm.valid[k] = sm.alive[k] = sm.updated[k] = True; sm.recv_frame[k] = sm.frame + 2
      sm.recv_time[k] = time.monotonic()
    ui_state.started, ui_state.status, ui_state._started_frame = True, UIStatus.ENGAGED, 0
    ui_state.has_longitudinal_control, ui_state.is_metric = long, False
    ui_state.road_name_toggle = ui_state.torque_bar = True; ui_state.chevron_metrics = 0
    ui_state.driving_notes.limit = limit*MPH
  ui_state.update_params(); sm.frame = 5
  T, cur = [0.0], None
  vars(rl)["get_time"] = lambda: T[0]
  n = ui_state.driving_notes
  def none(): n.reset()
  def curve(): n.reset(); n.slowdown.why = Why.CURVE
  def lim(): n.reset(); n.slowdown.why = Why.LIMIT
  def traf(): n.reset(); n.traffic._certain, n.traffic._crawled = True, 11*60+5
  S = [("gap_close", dict(speed=59,d=36,long=False), none), ("gap_very_close", dict(speed=65,d=23,long=False), none),
       ("gap_with_chevron", dict(speed=59,d=36,long=True), none), ("gap_comfortable", dict(speed=59,d=60,long=False), none),
       ("note_curve", dict(speed=41,d=45,long=True), curve), ("note_limit", dict(speed=52,d=60,long=True,limit=45), lim),
       ("note_traffic", dict(speed=7,d=6,long=False,cars=[(14,3.7),(12,-3.7),(6,0.0)]), traf), ("alert_hides_note", dict(speed=41,d=45,long=True,alert=True), curve)]
  full = rl.Rectangle(0, 0, gui_app.width, gui_app.height)
  it = gui_app.render()
  tgt = rl.load_render_texture(gui_app.width, gui_app.height)
  for name, kw, note in S:
    fill(**kw); note()
    for _ in range(40):
      next(it); T[0] += .05; sm.frame += 1; sm.updated["extrinsicsCalibration"] = True
      for k in list(sm.recv_frame): sm.recv_frame[k] = sm.frame
      rl.clear_background(rl.BLACK); view.render(full)
    print(name, "failed:", view.model_renderer.gap_line.failed, view._hud_renderer.note_pill.failed, "gap", view.model_renderer.gap_line.meter.shown)
    assert not view.model_renderer.gap_line.failed and not view._hud_renderer.note_pill.failed and not n.failed, name
    assert view.model_renderer.gap_line.meter.shown is not None, name
  # the message at the start of a drive is ours, and every other one is as sunnypilot made it
  from openpilot.selfdrive.selfdrived.events import EVENTS, ET, EventName, StartupAlert
  from openpilot.selfdrive.ui.onroad.alert_renderer import get_alert
  def message(kind, alert):
    fill(speed=0, d=36, long=False)
    m = messaging.new_message("selfdriveState"); s = m.selfdriveState
    s.alertType, s.alertText1, s.alertText2, s.alertSize, s.alertStatus = kind, alert.alert_text_1, alert.alert_text_2, alert.alert_size, alert.alert_status
    sm.data["selfdriveState"] = m.as_reader().selfdriveState
    next(it); rl.clear_background(rl.BLACK); view.render(full)
    if os.getenv("SHOT") and kind == "startupMaster/permanent": np.save(os.environ["SHOT"], np.array(rl.cpu.screen()))
    a = get_alert(sm); return a.text1, a.text2, a.status
  stock = EVENTS[EventName.startupMaster][ET.PERMANENT](None, None, None, False, 0, 0)
  assert "not tested" in stock.alert_text_1, "sunnypilot changed its message: look at ours again"
  assert message("startupMaster/permanent", stock) == ("PixelPilot", StartupAlert("x").alert_text_2, 0)
  others = 0
  for event, kinds in EVENTS.items():
    for kind, alert in kinds.items():
      if event != EventName.startupMaster and not callable(alert) and alert.alert_text_1:
        name = f"{event}/{kind}"; assert message(name, alert) == (alert.alert_text_1, alert.alert_text_2, alert.alert_status), name; others += 1
        if others > 400: break
  assert others > 50; print("our start message, and", others, "others as they were")
  # switched off, nothing of it is drawn
  from unittest import mock
  from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
  gap, pill = view.model_renderer.gap_line, view._hud_renderer.note_pill
  def drawn(note):
    fill(speed=65, d=23, long=False); note(); pill._alpha = 0.0
    with mock.patch.object(gap, "_draw") as g:
      for _ in range(3): next(it); view.render(full)
    return g.called, pill._alpha > 0
  assert drawn(curve) == (True, True) and drawn(traf) == (True, True)
  for option, note, want in ((Option.GAP, curve, (False, True)), (Option.SLOWDOWN, curve, (True, False)), (Option.TRAFFIC, traf, (True, False))):
    ui_state.pixel_options.set(option, False); assert drawn(note) == want, option; ui_state.pixel_options.set(option, True)
  print("the driving switches work")
  print("driving screen ok")
sys.stdout.flush(); os._exit(0)
