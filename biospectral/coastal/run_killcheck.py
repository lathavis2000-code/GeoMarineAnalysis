"""Kill-check driver.  python run_killcheck.py   (about 3-6 minutes on 4 cores)."""
import json, sys, time, os
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'src'))
from coastal import solver as S, design as D, validate as V

OUT = os.path.join(HERE, 'results'); os.makedirs(OUT, exist_ok=True)
NH, MOUTH, BUDGET, SEEDS, NRAND = 24, 0.2, 160, 5, 100
GEO = S.Geometry(nh=NH, mouth=MOUTH)
FLAT = np.ones((NH, NH))
W_REF = 0.760  # flat-basin forced peak (measured in validation, then fixed)
BAND = (0.9 * W_REF, 1.1 * W_REF)


def prob():
    return D.Problem(GEO, BAND, omega_ref=W_REF)


def task(arg):
    method, seed = arg
    P = prob()
    f = {'direct': P.J, 'eig_detune': P.E_detune, 'eig_localise': P.E_localise}[method]
    t = time.time()
    h, fx, n = D.es_minimize(f, NH, BUDGET, seed)
    return dict(method=method, seed=seed, h=h, fx=fx, n=n, time=time.time() - t, **P.metrics(h))


def rand_task(arg):
    kind, seed = arg
    rng = np.random.default_rng(1000 + seed)
    h = D.random_smooth(rng, NH) if kind == 'smooth' else D.random_blocks(rng, NH)
    return dict(kind=kind, seed=seed, h=h, **prob().metrics(h))


def copy_task(arg):
    name, seed, h = arg
    rng = np.random.default_rng(5000 + seed)
    out = []
    for i in range(20):
        dy, dx = int(rng.integers(-4, 5)), int(rng.integers(-6, 7))
        out.append(('translate', D.translate(h, dy, dx)))
    for i in range(20):
        out.append(('noise10', D.project(h * (1 + 0.1 * rng.normal(size=h.shape)))))
    out.append(('mirror', D.mirror_x(h)))
    res = []
    P = prob()
    for kind, hh in out:
        res.append(dict(src=name, seed=seed, kind=kind, **P.metrics(hh)))
    return res


def validation():
    v = {}
    n32, e32 = V.closed_modes(32); n64, e64 = V.closed_modes(64)
    v['closed_err_nh32'] = float(np.max(abs(n32[1:] - e32[1:]) / e32[1:]))
    v['closed_err_nh64'] = float(np.max(abs(n64[1:] - e64[1:]) / e64[1:]))
    ws = np.linspace(0.5, 2.8, 24)
    A, an = V.open_1d(24, ws); v['open1d_err_nh24'] = float(np.max(abs(A - an) / an))
    A, an = V.open_1d(48, ws); v['open1d_err_nh48'] = float(np.max(abs(A - an) / an))
    v['open1d_ws'] = ws.tolist(); v['open1d_ana'] = an.tolist(); v['open1d_num48'] = A.tolist()
    h = FLAT
    w, _ = S.modes(h, GEO, target=0.8 - 0.1j, k=10)
    i = int(np.argmin(abs(w - 0.8)))
    wp, Qf, Ap = V.q_forced(h, GEO, w[i].real)
    v.update(w_eig=[w[i].real, w[i].imag], Q_eig=float(S.Q_of(w[i])), w_peak=float(wp), Q_forced=float(Qf), A_peak=float(Ap))
    v['Q_rel_diff'] = float(abs(S.Q_of(w[i]) / Qf - 1))
    v['all_modes_below_2p6'] = [[float(x.real), float(x.imag), float(S.Q_of(x))] for x in w[np.argsort(w.real)] if x.real < 2.6]
    # same check on three random bathymetries
    rng = np.random.default_rng(7); rq = []
    for _ in range(3):
        hr = D.random_smooth(rng, NH)
        wr, _ = S.modes(hr, GEO, target=0.8 - 0.1j, k=10); j = int(np.argmin(abs(wr - 0.8)))
        wpr, Qfr, _a = V.q_forced(hr, GEO, wr[j].real)
        rq.append([float(S.Q_of(wr[j])), float(Qfr), float(wr[j].real), float(wpr)])
    v['random_bathy_Q_eig_vs_forced'] = rq
    # Q vs mouth width (feasibility map) and sea-size / resolution sensitivity
    sc = []
    for m in (0.1, 0.15, 0.2, 0.3, 0.4):
        g = S.Geometry(nh=NH, mouth=m); ww, _ = S.modes(FLAT, g, target=0.8 - 0.1j, k=8); j = int(np.argmin(abs(ww - 0.8)))
        sc.append([m, float(ww[j].real), float(S.Q_of(ww[j]))])
    v['mouth_scan'] = sc
    sens = []
    for (nh, sw, sl) in ((24, 3.0, 1.25), (24, 5.0, 1.5), (36, 3.0, 1.25)):
        g = S.Geometry(nh=nh, mouth=MOUTH, sea_w=sw, sea_len=sl); ww, _ = S.modes(np.ones((nh, nh)), g, target=0.8 - 0.1j, k=8)
        j = int(np.argmin(abs(ww - 0.8))); sens.append([nh, sw, sl, float(ww[j].real), float(S.Q_of(ww[j]))])
    v['sensitivity'] = sens
    return v


def main():
    t0 = time.time()
    res = {'config': dict(NH=NH, MOUTH=MOUTH, BUDGET=BUDGET, SEEDS=SEEDS, NRAND=NRAND, BAND=BAND, W_REF=W_REF)}
    res['validation'] = validation()
    print('validation done', round(time.time() - t0), 's', flush=True)
    P = prob(); res['flat'] = P.metrics(FLAT)
    with Pool(4) as pool:
        opt = pool.map(task, [(m, s) for m in ('direct', 'eig_detune', 'eig_localise') for s in range(SEEDS)])
        print('optimisers done', round(time.time() - t0), 's', flush=True)
        rnd = pool.map(rand_task, [(k, s) for k in ('smooth', 'blocks') for s in range(NRAND)])
        print('random done', round(time.time() - t0), 's', flush=True)
        # copies of each eigen design (both variants) and of each direct design
        cp = pool.map(copy_task, [(o['method'], o['seed'], o['h']) for o in opt])
    # eigen-design mode diagnostics (Q, omega, IPR of lowest modes)
    for o in opt:
        w, Vv = S.modes(o['h'], GEO, target=0.76 - 0.1j, k=10)
        j = int(np.argmin(abs(w - 0.76)))
        o['lowest_mode'] = [float(w[j].real), float(w[j].imag), float(S.Q_of(w[j])), *map(float, S.mode_metrics(Vv[:, j], GEO))]
    wsw = np.linspace(0.5 * W_REF, 1.4 * W_REF, 91)
    curves = {'w': wsw.tolist(), 'flat': S.amplification(FLAT, wsw, GEO).tolist()}
    for m in ('direct', 'eig_detune', 'eig_localise'):
        for o in opt:
            if o['method'] == m and o['seed'] == 0:
                curves[m + '_seed0'] = S.amplification(o['h'], wsw, GEO).tolist()
    # median-J random smooth curve
    sm = sorted([r for r in rnd if r['kind'] == 'smooth'], key=lambda r: r['J_in'])[len(rnd) // 4]
    curves['random_smooth_median'] = S.amplification(sm['h'], wsw, GEO).tolist()
    res['curves'] = curves
    res['opt'] = [{k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in o.items() if k != 'h'} for o in opt]
    res['rand'] = [{k: v for k, v in r.items() if k != 'h'} for r in rnd]
    res['copies'] = [c for cc in cp for c in cc]
    res['wall_s'] = time.time() - t0
    np.savez(os.path.join(OUT, 'designs.npz'), **{f"{o['method']}_{o['seed']}": o['h'] for o in opt},
             **{f"rand_{r['kind']}_{r['seed']}": r['h'] for r in rnd[:5] + rnd[NRAND:NRAND + 5]})
    json.dump(res, open(os.path.join(OUT, 'killcheck.json'), 'w'), indent=1)
    print('total', round(time.time() - t0), 's')


if __name__ == '__main__':
    main()
