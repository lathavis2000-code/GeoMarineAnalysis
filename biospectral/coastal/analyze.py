"""Verdict + figures from results/killcheck.json (rules from PREREGISTRATION.txt)."""
import json, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, 'results')
res = json.load(open(os.path.join(R, 'killcheck.json')))
sys.path.insert(0, os.path.join(HERE, 'src'))
LAB = 'research simulation, nondimensional, idealised; not validated against real harbor data'
v = res['validation']; flat = res['flat']
opt = res['opt']
def arr(m, key): return np.array([o[key] for o in sorted([o for o in opt if o['method'] == m], key=lambda o: o['seed'])])
out = {}
checks = dict(closed_ok=v['closed_err_nh32'] < 0.01, open1d_ok=v['open1d_err_nh24'] < 0.05, Q_consistent=v['Q_rel_diff'] < 0.10, Q_ge_3=v['Q_eig'] >= 3)
out['solver_checks'] = {k: bool(x) for k, x in checks.items()}
J = {m: arr(m, 'J_in') for m in ('direct', 'eig_detune', 'eig_localise')}
Jo = {m: arr(m, 'J_out') for m in J}
out['J_in'] = {m: dict(vals=J[m].tolist(), median=float(np.median(J[m]))) for m in J}
out['J_out'] = {m: dict(vals=Jo[m].tolist(), median=float(np.median(Jo[m]))) for m in J}
out['J_wide'] = {m: float(np.median(arr(m, 'J_wide'))) for m in J}
out['flat'] = flat
best = min(('eig_detune', 'eig_localise'), key=lambda m: np.median(J[m]))
out['eigen_variant_used'] = best
rs = {k: np.array([r['J_in'] for r in res['rand'] if r['kind'] == k]) for k in ('smooth', 'blocks')}
out['random'] = {k: dict(median=float(np.median(x)), p10=float(np.percentile(x, 10)), min=float(x.min()), max=float(x.max())) for k, x in rs.items()}
ej = float(np.median(J[best]))
out['frac_random_le_eigen'] = {k: float((x <= ej).mean()) for k, x in rs.items()}
beats_random = all(ej < np.percentile(x, 10) for x in rs.values())
wins = int((J[best] < J['direct']).sum())
beats_direct = (ej < np.median(J['direct'])) and wins >= 4
out.update(beats_random=bool(beats_random), beats_direct=bool(beats_direct), paired_wins_vs_direct=wins)
# also: does the eigen design beat flat at all
out['eigen_vs_flat_pct'] = float(100 * (ej / flat['J_in'] - 1)); out['direct_vs_flat_pct'] = float(100 * (np.median(J['direct']) / flat['J_in'] - 1))
# copies
cp = res['copies']
cps = {}
for m in ('eig_detune', 'eig_localise', 'direct'):
    for kind in ('translate', 'noise10', 'mirror'):
        x = np.array([c['J_in'] for c in cp if c['src'] == m and c['kind'] == kind])
        cps[f'{m}/{kind}'] = dict(median=float(np.median(x)), min=float(x.min()), max=float(x.max()), n=int(x.size))
out['copies'] = cps
# fraction of translated copies at least as good as their own design
fr = {}
for m in ('eig_detune', 'eig_localise', 'direct'):
    own = {o['seed']: o['J_in'] for o in opt if o['method'] == m}
    x = [c['J_in'] <= own[c['seed']] for c in cp if c['src'] == m and c['kind'] == 'translate']
    fr[m] = float(np.mean(x))
out['frac_translated_copies_at_least_as_good_as_design'] = fr
out['lowest_mode'] = {m: np.array([o['lowest_mode'] for o in opt if o['method'] == m]).mean(0).tolist() for m in J}
out['time_per_run_s'] = {m: float(np.mean([o['time'] for o in opt if o['method'] == m])) for m in J}
if not all(checks.values()): verdict = 'KILL (solver check or Q<3 failed)'
elif not beats_random and not beats_direct: verdict = 'KILL'
elif beats_random and beats_direct: verdict = 'CONTINUE'
else: verdict = 'CONTINUE-WITH-CHANGES'
out['verdict'] = verdict
json.dump(out, open(os.path.join(R, 'analysis.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))

def stamp(fig): fig.text(0.5, 0.005, LAB, ha='center', fontsize=7, color='0.35')
c = res['curves']; w = np.array(c['w'])
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
a = ax[0]
a.axvspan(*res['config']['BAND'], color='0.9', label='design band')
for k, lab, col in (('flat', 'flat h=1', 'k'), ('direct_seed0', 'direct min (seed 0)', 'C0'), ('eig_detune_seed0', 'eigen detune (seed 0)', 'C1'), ('eig_localise_seed0', 'eigen localise (seed 0)', 'C2'), ('random_smooth_median', 'random smooth (25th pct)', '0.6')):
    a.plot(w, c[k], label=lab, color=col, lw=1.5)
a.set_xlabel('incident angular frequency (nondim.)'); a.set_ylabel('harbor rms amplification A'); a.legend(fontsize=7); a.set_title('Forced response')
a = ax[1]
data = [J['direct'], J['eig_detune'], J['eig_localise'], rs['smooth'], rs['blocks']]
names = ['direct\n(5 seeds)', 'eigen\ndetune', 'eigen\nlocalise', 'random\nsmooth', 'random\nblocks']
a.boxplot(data[3:], positions=[4, 5], widths=0.5, showfliers=False)
for i, d in enumerate(data[:3]): a.scatter(np.full(len(d), i + 1) + np.linspace(-.1, .1, len(d)), d, s=22, zorder=3)
a.axhline(flat['J_in'], color='k', ls='--', lw=1, label='flat basin'); a.set_xticks([1, 2, 3, 4, 5]); a.set_xticklabels(names, fontsize=8)
a.set_ylabel('J = max amplification in band (lower better)'); a.legend(fontsize=7); a.set_title('Peak in-band amplitude')
fig.tight_layout(rect=(0, 0.03, 1, 1)); stamp(fig); fig.savefig(os.path.join(R, 'fig_response_and_nulls.png'), dpi=130)
# bathymetry maps
d = np.load(os.path.join(R, 'designs.npz'))
fig, ax = plt.subplots(1, 3, figsize=(10, 3.4))
for a, k, t in zip(ax, ('direct_0', 'eig_detune_0', 'eig_localise_0'), ('direct (seed 0)', 'eigen detune (seed 0)', 'eigen localise (seed 0)')):
    im = a.imshow(d[k], origin='upper', vmin=0.5, vmax=1.5, cmap='viridis'); a.set_title(t, fontsize=9); a.set_xticks([]); a.set_yticks([])
    a.set_xlabel('mouth at top edge', fontsize=7)
fig.colorbar(im, ax=ax, shrink=0.8, label='depth h'); stamp(fig); fig.savefig(os.path.join(R, 'fig_bathymetry.png'), dpi=130)
# validation fig
fig, ax = plt.subplots(1, 3, figsize=(12, 3.6))
ax[0].plot(v['open1d_ws'], v['open1d_ana'], 'k-', label='analytic'); ax[0].plot(v['open1d_ws'], v['open1d_num48'], 'r.', label='numeric nh=48')
ax[0].set_title('1D open-end analytic check'); ax[0].set_xlabel('omega'); ax[0].set_ylabel('A'); ax[0].legend(fontsize=7)
ms = np.array(v['mouth_scan']); ax[1].plot(ms[:, 0], ms[:, 2], 'o-'); ax[1].axhline(3, color='r', ls='--', label='Q=3 kill line')
ax[1].set_xlabel('mouth width / basin width'); ax[1].set_ylabel('Q of lowest mode'); ax[1].set_title('Q vs mouth width'); ax[1].legend(fontsize=7)
q = np.array([[v['Q_eig'], v['Q_forced']]] + [[r[0], r[1]] for r in v['random_bathy_Q_eig_vs_forced']])
ax[2].plot([3, 7], [3, 7], 'k-', lw=.8); ax[2].plot(q[:, 0], q[:, 1], 'o'); ax[2].set_xlabel('Q from complex eigenvalue'); ax[2].set_ylabel('Q from forced half-width'); ax[2].set_title('Eigen vs forced Q (flat + 3 random)')
fig.tight_layout(rect=(0, 0.03, 1, 1)); stamp(fig); fig.savefig(os.path.join(R, 'fig_validation.png'), dpi=130)
