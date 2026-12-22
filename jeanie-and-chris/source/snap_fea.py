"""Estimate how far the PLA lid must stretch to unsnap, and how hard you have to pull.

Linear finite elements on a quarter of the lid (mirror symmetry), square corners, no ribs or
finger notches, PLA at 3000 MPa. The base is treated as rigid, which overstates the pull a little.
    pip install scikit-fem scipy
    python jeanie-and-chris/source/snap_fea.py
Writes reports/snap-fea.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from skfem import Basis, ElementHex2, ElementVector, MeshHex, condense, solve
from skfem.helpers import sym_grad
from skfem.models.elasticity import lame_parameters, linear_elasticity

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402

YOUNG, POISSON = 3000.0, 0.35
FRICTION = (0.25, 0.45)          # range for printed PLA on PLA
BOX = json.loads((B.REPORTS / "geometry.json").read_text())["box"]
X, Y, H = BOX["closed_outer"][0] / 2, BOX["closed_outer"][1] / 2, BOX["lid_height"]
WALL = B.LIP_STEP - B.LID_FIT
TOP = B.LID_TOP


def axis(length, bump=None):
    marks = {0, WALL, length} | ({bump - B.SNAP_L / 2, bump + B.SNAP_L / 2} if bump else set())
    marks = sorted(marks)
    out = []
    for a, b in zip(marks, marks[1:]):
        out += list(np.linspace(a, b, max(1, round((b - a) / 4)) + 1)[:-1])
    return np.array(out + [length])


def push(flex):
    """Force on one long-wall bump (N) and peak principal strain when it moves out by flex mm."""
    zb = B.SNAP_Z
    z = np.unique(np.r_[0, zb - .4, np.linspace(zb + .4, H - TOP, 9), H])
    m = MeshHex.init_tensor(axis(X, B.SNAP_IN), axis(Y), z)
    q = m.p[:, m.t].mean(1)
    m = m.restrict(np.where((q[0] < WALL) | (q[1] < WALL) | (q[2] > H - TOP))[0])
    basis = Basis(m, ElementVector(ElementHex2()), intorder=4)
    K = linear_elasticity(*lame_parameters(YOUNG, POISSON)).assemble(basis)
    p = basis.doflocs
    comp = np.zeros(basis.N, int)
    for block in (basis.nodal_dofs, basis.edge_dofs, basis.facet_dofs, basis.interior_dofs):
        for i in range(block.shape[0]):
            comp[block[i]] = i % 3
    at = lambda i, v: abs(p[i] - v) < 1e-6
    fixed = (at(0, X) & (comp == 0)) | (at(1, Y) & (comp == 1)) | (at(0, X) & at(1, Y) & (comp == 2))
    bump = (abs(p[2] - zb) < .41) & at(1, WALL) & (abs(p[0] - B.SNAP_IN) < B.SNAP_L / 2 + 1e-6) & (comp == 1)
    u = np.zeros(basis.N)
    u[bump] = -flex
    u = solve(*condense(K, x=u, D=np.where(fixed | bump)[0]))
    strain = np.moveaxis(np.array(sym_grad(basis.interpolate(u))), (0, 1), (-2, -1))
    return abs((K @ u)[bump].sum()), np.linalg.eigvalsh(strain)[..., -1].max()


def main():
    nominal = B.SNAP_P - B.LID_FIT
    force, strain = push(nominal)
    rows = []
    for flex in (nominal - 0.1, nominal, nominal + 0.1):         # linear, so scale for print tolerance
        k = flex / nominal
        pull = [4 * force * k * (1 + mu) / (1 - mu) for mu in FRICTION]   # 45 degree flanks
        rows.append(dict(wall_flex_mm=round(flex, 2), force_per_bump_N=round(force * k, 2),
                         peak_strain_percent=round(100 * strain * k, 2),
                         pull_to_open_N=[round(v, 1) for v in pull]))
    out = dict(young_MPa=YOUNG, friction=FRICTION, bumps=4, centre_from_corner=B.SNAP_IN, cases=rows)
    (B.REPORTS / "snap-fea.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
