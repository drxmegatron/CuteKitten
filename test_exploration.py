import unittest
from unittest.mock import patch
from desktop_world import WindowRect
from exploration import ExplorationMap,Icon
import test_controls

WORK=(0,0,1600,950)
RECT=WindowRect(1,510,415,1100,900)
ICONS=[Icon(190,770,238,818),Icon(230,610,278,658),Icon(260,455,308,503)]

class ExplorationTests(unittest.TestCase):
    def test_high_window_has_candidate_climb_not_jump(self):
        g=ExplorationMap(WORK,[RECT],400,946,icons=ICONS)
        self.assertEqual(g.summary(),dict(visible_ledges=1,jump_reachable=0,additional_climb_ledges=1,edge_attempts=2,icon_targets=3))
        routes=g.routes(True);regular=g.routes()
        ledges=[p for p in g.points if p.kind=="ledge"]
        self.assertTrue(all(p.id not in regular for p in ledges))
        self.assertTrue(all(any(e.kind=="climb" for e in routes[p.id]) for p in ledges))
        top=max((p for p in g.points if p.kind=="icon"),key=lambda p:-p.y)
        self.assertEqual(sum(e.kind=="icon_hop" for e in routes[top.id]),3)
        for route in regular.values():self.assertFalse(any(e.experimental for e in route))

    def test_occluded_wall_icon_and_edge_not_proposed(self):
        # The front window blocks the left side of the high window as well as
        # an icon and the left screen edge.
        front=WindowRect(2,0,300,530,945)
        g=ExplorationMap(WORK,[front,RECT],400,946,icons=ICONS)
        self.assertFalse(any(p.kind=="icon" for p in g.points))
        self.assertFalse(any(p.kind=="edge" and p.x==0 for p in g.points))
        self.assertFalse(any(e.kind=="climb" and g.points[e.end].window==1 and g.points[e.start].x<510 for e in g.links))

    def test_no_climb_if_wall_bottom_is_out_of_reach(self):
        g=ExplorationMap(WORK,[WindowRect(1,510,380,1100,610)],400,946)
        self.assertEqual(g.summary()["additional_climb_ledges"],0)

    def test_ordinary_multihop_route_remains_available(self):
        g=ExplorationMap(WORK,[WindowRect(2,900,600,1470,725),WindowRect(1,450,770,1060,920)],400,946)
        self.assertGreaterEqual(g.summary()["jump_reachable"],2)
        self.assertFalse(any(e.experimental for route in g.routes().values() for e in route))

    def test_stale_support_and_small_screen_fail_closed(self):
        self.assertEqual(ExplorationMap(WORK,[RECT],700,415,999).routes(True),{})
        with self.assertRaises(ValueError):ExplorationMap((0,0,200,400),[],100,396)

    def test_map_graph_bounded_and_all_paths_continuous(self):
        rects=[WindowRect(i,150+i*25,250+i*10,1000+i*10,900) for i in range(1,80)]
        g=ExplorationMap(WORK,rects,400,946,icons=ICONS*40)
        self.assertLess(len(g.points),500)
        for target,route in g.routes(True).items():
            start=g.origin
            for edge in route:
                self.assertEqual(start,edge.start);self.assertGreater(edge.cost,0);start=edge.end
            self.assertEqual(start,target)

class MapCommandTests(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub
    def test_desktop_map_read_only(self):
        p=self.obj
        self.assertIn("off",p.command("desktop map"))
        p.windows.ok=True
        p.windows.rects=[RECT]
        from desktop_world import surfaces_from_rects
        p.windows.scan=lambda *a,**kw:surfaces_from_rects([RECT],p.work())
        p.command("desktop on")
        before=(p.world.x,p.world.y,p.motion.clip,p.interaction_id)
        self.assertIn("planning only",p.command("desktop map"))
        self.assertEqual(before,(p.world.x,p.world.y,p.motion.clip,p.interaction_id))
        self.assertIsNone(p.world.flight)
