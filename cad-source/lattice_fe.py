"""
Tiny 2D frame (Euler-beam) model for the squeeze patterns in the flexible pads.

Every wall of the pattern is a beam (axial + bending), the back layer is fixed and the skin is a
rigid plate pushed 1 mm toward the back. The reaction is the pad stiffness in N per mm of squeeze.
Material: Siraya Tenacious Flex 70A, E = 10 MPa (TDS); walls 1.0 mm thick; beam depth = pad height.

    python lattice_fe.py        # prints the comparison used to choose the v5 pattern
"""
import math

import numpy as np

E, T = 10.0, 1.0


def _add(nodes, p, tol=1e-6):
    for i, q in enumerate(nodes):
        if abs(q[0] - p[0]) < tol and abs(q[1] - p[1]) < tol:
            return i
    nodes.append(p)
    return len(nodes) - 1


def solve(nodes, elems, back, skin, depth):
    n = len(nodes)
    K = np.zeros((3 * n, 3 * n))
    A, I = depth * T, depth * T ** 3 / 12
    for i, j in elems:
        (x1, y1), (x2, y2) = nodes[i], nodes[j]
        L = math.hypot(x2 - x1, y2 - y1)
        c, s = (x2 - x1) / L, (y2 - y1) / L
        k = np.zeros((6, 6))
        k[0, 0] = k[3, 3] = E * A / L
        k[0, 3] = k[3, 0] = -E * A / L
        b = np.array([[12 / L ** 3, 6 / L ** 2, -12 / L ** 3, 6 / L ** 2], [6 / L ** 2, 4 / L, -6 / L ** 2, 2 / L],
                      [-12 / L ** 3, -6 / L ** 2, 12 / L ** 3, -6 / L ** 2], [6 / L ** 2, 2 / L, -6 / L ** 2, 4 / L]]) * E * I
        for a, ia in enumerate((1, 2, 4, 5)):
            for bb, ib in enumerate((1, 2, 4, 5)):
                k[ia, ib] += b[a, bb]
        r = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        R = np.zeros((6, 6))
        R[:3, :3] = r
        R[3:, 3:] = r
        d = [3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]
        K[np.ix_(d, d)] += R.T @ k @ R
    fixed = {}
    for b_ in back:
        fixed.update({3 * b_: 0.0, 3 * b_ + 1: 0.0, 3 * b_ + 2: 0.0})
    for s_ in skin:
        fixed.update({3 * s_: 0.0, 3 * s_ + 1: -1.0, 3 * s_ + 2: 0.0})
    free = [d for d in range(3 * n) if d not in fixed]
    u = np.zeros(3 * n)
    for d, v in fixed.items():
        u[d] = v
    Kff = K[np.ix_(free, free)]
    Kfc = K[np.ix_(free, list(fixed))]
    u[free] = np.linalg.solve(Kff + 1e-9 * np.eye(len(free)), -Kfc @ np.array(list(fixed.values())))
    F = K @ u
    return -sum(F[3 * s_ + 1] for s_ in skin)


def wave_struts(x_nodes, w_bot, w_top, amp, m=10):
    """S-curved ('ogee') diamond lattice. x_nodes: cell boundary x's; w_bot/w_top: functions of x;
    amp(strut_length, band_height) -> S amplitude. Returns list of polylines [(x, w), ...]."""
    lines = []
    for x0, x1 in zip(x_nodes[:-1], x_nodes[1:]):
        uc = (x0 + x1) / 2
        for edge in ("bot", "top"):
            wb = w_bot(uc) if edge == "bot" else w_top(uc)
            p0 = (uc, wb)
            for xe in (x0, x1):
                p1 = (xe, (w_bot(xe) + w_top(xe)) / 2)
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                L = math.hypot(dx, dy)
                nx, ny = -dy / L, dx / L
                if (edge == "top" and ny > 0) or (edge == "bot" and ny < 0):
                    nx, ny = -nx, -ny          # mirror-symmetric ogee: first half bulges into the band
                s = amp(L, w_top(uc) - w_bot(uc))
                lines.append([(p0[0] + dx * t + nx * s * math.sin(2 * math.pi * t),
                               p0[1] + dy * t + ny * s * math.sin(2 * math.pi * t))
                              for t in (k / m for k in range(m + 1))])
    return lines


def stiffness(lines, w_bot_level, w_top_level, depth):
    nodes, el, back, skin = [], [], set(), set()
    for pl in lines:
        ids = [_add(nodes, p) for p in pl]
        el += list(zip(ids[:-1], ids[1:]))
        for i, p in zip(ids, pl):
            if abs(p[1] - w_bot_level) < 1e-6:
                back.add(i)
            if abs(p[1] - w_top_level) < 1e-6:
                skin.add(i)
    return solve(nodes, el, back, skin, depth)


def amp_rule(L, band):
    """S amplitude: 20 % of strut length, capped at 30 % of the band height."""
    return min(0.2 * L, 0.3 * band)


if __name__ == "__main__":
    pad = (45.0, 86.0, 1.45, 8.6, 34.9)
    for n in (3, 4):
        xs = [pad[0] + (pad[1] - pad[0]) * i / n for i in range(n + 1)]
        straight = stiffness(wave_struts(xs, lambda x: pad[2], lambda x: pad[3], lambda L, b: 0.0), pad[2], pad[3], pad[4])
        wave = stiffness(wave_struts(xs, lambda x: pad[2], lambda x: pad[3], amp_rule), pad[2], pad[3], pad[4])
        print(f"pad n={n}: straight diamonds {straight:5.1f} N/mm | S-curved {wave:5.1f} N/mm")
    fing = (96.0, 130.0, 6.55, 10.0, 15.0)
    xs = [fing[0] + (fing[1] - fing[0]) * i / 3 for i in range(4)]
    for nm, a in (("straight", lambda L, b: 0.0), ("S-curved", amp_rule)):
        print(f"finger n=3 {nm}: {stiffness(wave_struts(xs, lambda x: fing[2], lambda x: fing[3], a), fing[2], fing[3], fing[4]):5.1f} N/mm")
