/**
 * Stoelen: a spreekkamer seen from above. A low round table on a rug, one
 * chair drawn up to it, and a second chair standing a little apart, turned
 * away. As the pointer comes near the table, the second chair turns toward it
 * and slides in, on a spring: someone coming to sit beside you. A dot on the
 * table top is the rest mark; when the chair answers, the bright goes to it.
 * The slider is the reach, in world units from the table.
 *
 * The pattern: a field with one part answering. A spring on the turn and one
 * on the slide, a falloff by distance, a hit test on the ground plane.
 */
const {
  Cam, clamp, facing, fit, lerp, prism, proj, rad, rings, circ, unproj, spring, stepS,
  flatDot, mk, place, pointer, put, register, disposer, solid,
} = HL;

const W = 30, D = 30, SEAT = 15, BACK = 42, BT = 8, CR = 6;
const TR = 20, TH = 18, PED = 4;
const A_POS = [-46, -8];
// chair B slides along a path behind the table: from apart and turned away, to beside chair A
const B_FAR = [16, -56], B_NEAR = [-10, -44];

/** Moves and turns a ring: its samples and their normals, by `ang` degrees about the origin, then by (dx, dy). */
const turn = (ring, ang, dx, dy) => {
  const c = Math.cos(rad(ang)), s = Math.sin(rad(ang));
  return ring.map((q) => ({ u: q.u * c - q.v * s + dx, v: q.u * s + q.v * c + dy, nu: q.nu * c - q.nv * s, nv: q.nu * s + q.nv * c }));
};

/** The chair's two solids in its own frame, facing -v: a seat, and a back along its rear edge. */
const SEAT_R = rings(-W / 2, -D / 2, W / 2, D / 2 - BT + 2, CR, 1.6);
const BACK_R = rings(-W / 2, D / 2 - BT, W / 2, D / 2, 3, 1.2);

/** The angle that points a chair at (cx, cy) toward the table at the origin. */
const toTable = (cx, cy) => (Math.atan2(-cy, -cx) * 180) / Math.PI + 90;

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  const C = Cam(45, 0.5, 1.95);
  fit(C, [[-78, -78, 0], [42, 42, 0], [42, -78, 0], [-78, 42, 0], [-46, -60, BACK + 4], [30, -70, BACK + 4]], 200, 166);
  const P = proj(C), front = facing(C);
  let reach = value;

  const g = mk("g", {}, svg);
  // the rug: a thin plate under everything
  const [rr, ri] = rings(-76, -76, 40, 40, 16, 2);
  put(solid(g), prism(P, front, rr, ri, -1.6, 0));

  // the two chairs stand behind the table, so they are painted before it
  const aAng = toTable(A_POS[0], A_POS[1]);
  const chairA = { back: solid(g), seat: solid(g) };
  const chairB = { back: solid(g), seat: solid(g) };

  // the table: foot, pedestal, top, and the rest mark on the top
  const tbl = mk("g", {}, g);
  const foot = circ(11, 48), ped = circ(PED, 32), top = circ(TR, 96), topIn = circ(TR - 1.6, 96);
  put(solid(tbl), prism(P, front, foot, null, 0, 1.6));
  put(solid(tbl), prism(P, front, ped, null, 1.6, TH - 2));
  const topEl = solid(tbl);
  put(topEl, prism(P, front, top, topIn, TH - 2, TH));
  const dot = flatDot(tbl, C, 1.6, "dot");
  place(dot, P(0, 0, TH));


  function drawChair(ch, ang, cx, cy) {
    const s = SEAT_R.map((r) => turn(r, ang, cx, cy)), b = BACK_R.map((r) => turn(r, ang, cx, cy));
    put(ch.seat, prism(P, front, s[0], s[1], 0, SEAT));
    put(ch.back, prism(P, front, b[0], b[1], 0, BACK));
    // paint the nearer of the two last: depth grows with x + y
    const bc = turn([{ u: 0, v: D / 2 - BT / 2, nu: 0, nv: 1 }], ang, cx, cy)[0];
    const backNearer = bc.u + bc.v > cx + cy;
    if (backNearer) ch.seat.g.after(ch.back.g); else ch.back.g.after(ch.seat.g);
  }
  drawChair(chairA, aAng, A_POS[0], A_POS[1]);

  const REST_TURN = 62;
  const turnS = spring(REST_TURN), slideS = spring(0);
  let drawnB = "";

  const B = register(stage, (dt) => {
    const m1 = stepS(turnS, dt), m2 = stepS(slideS, dt);
    const key = turnS.x.toFixed(2) + "," + slideS.x.toFixed(2);
    if (key !== drawnB) {
      drawnB = key;
      const bx = lerp(B_FAR[0], B_NEAR[0], slideS.x), by = lerp(B_FAR[1], B_NEAR[1], slideS.x);
      drawChair(chairB, toTable(bx, by) - turnS.x, bx, by);
    }
    return m1 || m2;
  });
  bag.add(B.unregister);

  function answer(over) {
    let f = 0;
    if (over) f = clamp(1 - Math.hypot(over[0], over[1]) / reach, 0, 1);
    turnS.t = lerp(REST_TURN, 0, f);
    slideS.t = f;
    const on = f > 0.05;
    chairB.seat.sil.classList.toggle("hi", on);
    chairB.back.sil.classList.toggle("hi", on);
    dot.setAttribute("class", on ? "dot m" : "dot");
    read.textContent = on ? `${Math.round(lerp(REST_TURN, 0, f))}°` : "rest";
    B.wake();
  }

  bag.add(pointer(stage, {
    move: (p) => answer(unproj(C, p[0], p[1], 0)),
    leave: () => answer(null),
  }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { reach = v; },
    destroy: bag.dispose,
  };
}

hairline({
  name: "stoelen",
  means: "Two chairs at a low table: as the pointer nears, the second chair turns and draws up beside the first.",
  rules: [1, 3, 5, 8],
  range: [60, 95, 140],
  tour: [[300, 200], [230, 190], [200, 175], null],
  mount,
});
