import ast, math, sys
import numpy as np
src = open(sys.argv[1]).read()
tree = ast.parse(src)
keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("cross_section", "line_strength_at")]
ns = dict(np=np, math=math, C2=1.4387769, MASS={1: 18.0}, )
exec(compile(ast.Module(body=keep, type_ignores=[]), "x", "exec"), ns)
rng = np.random.default_rng(1)
nu0, nu1, df = 2000.0, 2100.0, 0.005
nfine = int(round((nu1 - nu0) / df)) + 1
nl = 600
L = dict(M=np.ones(nl, int), gid=np.full(nl, 11), nu=rng.uniform(2025, 2075, nl), S=10 ** rng.uniform(-22, -19, nl),
         ga=rng.uniform(0.05, 0.1, nl), gs=np.zeros(nl), E=np.zeros(nl), n=np.full(nl, 0.7), d=np.zeros(nl))
qtab = {11: (np.array([100.0, 400.0]), np.array([1.0, 1.0]))}
nu = nu0 + np.arange(nfine) * df
band = (nu >= 2030) & (nu <= 2070)
for p in (1013.25, 375.9, 220.0):
    a = ns["cross_section"](L, p, 280.0, qtab, nu0, nfine, near=1.0, cut=25.0, chunk=200)
    r = ns["cross_section"](L, p, 280.0, qtab, nu0, nfine, near=25.0, cut=25.0, chunk=20)
    ia, ir = a[band].sum() * df, r[band].sum() * df
    out = [f"p={p:7.2f} hPa  integrated sigma: used/ref = {ia/ir:.6f}"]
    for tau_mean in (0.5, 1.5, 3.0):
        N = tau_mean / r[band].mean()
        ta, tr = np.exp(-N * a[band]).mean(), np.exp(-N * r[band]).mean()
        out.append(f"  band T ref {tr:.5f} used {ta:.5f} rel diff {(ta-tr)/tr:+.2e}")
    print("\n".join(out))
