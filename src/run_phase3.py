"""Phase 3 analysis: sampling, estimation and inference (exported from notebooks/phase3_analysis.ipynb).
Run:  python src/run_phase3.py   (reads data/*.csv; writes figures/p3_* and reports/phase3/tables/p3_*; seed 1405)"""

# ----------------------------------------------------------------------
import sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
if "ipykernel" not in sys.modules:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

warnings.filterwarnings("ignore")
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 40)
try:
    ROOT = Path(__file__).resolve().parents[1]
except NameError:
    ROOT = Path.cwd().resolve().parent
DATA = ROOT / "data"; FIG = ROOT / "figures"; TAB = ROOT / "reports" / "phase3" / "tables"
for d_ in (FIG, TAB): d_.mkdir(parents=True, exist_ok=True)

RANDOM_SEED = 1405; rng = np.random.default_rng(RANDOM_SEED)       # all simulation / bootstrap uses this seed
NREP = 5000                                                         # simulated samples (Step 2)
NBOOT = 10000                                                       # bootstrap resamples (Step 7)
ALPHA = 0.05
plt.rcParams.update({"savefig.dpi": 200, "font.size": 10, "axes.titlesize": 11,
                     "axes.spines.top": False, "axes.spines.right": False})
R = {}
def save_tab(df_, name, index=False):
    df_.to_csv(TAB / f"p3_table_{name}.csv", index=index); return df_
def savefig(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, bbox_inches="tight"); plt.show(); plt.close(fig)

# ----------------------------------------------------------------------
# ---- data: same linkage, recoding and analytic sample A as in Phases 1-2 (one record per participant)
uds = pd.read_csv(DATA / "udslong_imputed.csv"); mri = pd.read_csv(DATA / "mriscanclean.csv")
df = uds.merge(mri.drop(columns="NACCUDSD"), on="NACCID", how="inner", validate="one_to_one")
assert len(df) == 1237 and df.NACCID.is_unique
FRONT = ["CAUDALMIDDLEFRONTAL", "ROSTRALMIDDLEFRONTAL", "SUPERIORFRONTAL"]
FRONT_COLS = [f"{h}_{r}_AVGTH" for h in ("LH", "RH") for r in FRONT]
d = df.copy(); tb = d["TRAILB"]
d["TRAILB_obs"]  = tb.where(tb.notna() & (tb % 1 == 0) & tb.between(1, 300))   # observed whole seconds, 1-300 (Phase 1 definition)
d["FRONTAL_THK"] = d[FRONT_COLS].mean(axis=1)                                   # mean of 6 frontal AVGTH values (mm)
d["LIV_grp"] = d.NACCLIVS.map({1: "Alone", 2: "Spouse/partner", 3: "Relative/friend", 4: "Group"})
d["DX"]      = d.NACCUDSD.map({1: "Normal", 2: "Impaired-not-MCI", 3: "MCI", 4: "Dementia"})
A = d[(d.NACCAGE >= 65) & d.NACCLIVS.isin([1, 2, 3, 4])].copy()
A["LOGTB"] = np.log10(A.TRAILB_obs)                                             # log10 seconds
# events as defined (group-blind quartiles) in Phase 2
Q3_TRAILB = float(A.TRAILB_obs.quantile(0.75)); Q1_THK = float(A.FRONTAL_THK.quantile(0.25))
A["slow"] = np.where(A.TRAILB_obs.notna(), (A.TRAILB_obs > Q3_TRAILB).astype(float), np.nan)
A["thin"] = (A.FRONTAL_THK < Q1_THK).astype(int)
A["impaired"] = (A.NACCUDSD != 1).astype(int)
GROUPS = ["Alone", "Spouse/partner", "Relative/friend", "Group"]
AL = A[A.NACCLIVS == 1]; SP = A[A.NACCLIVS == 2]                                # primary contrast groups
print("Sample A:", len(A), "| TRAILB observed:", int(A.TRAILB_obs.notna().sum()), "| alone:", len(AL), "| spouse/partner:", len(SP))
print("Alone vs spouse/partner with observed TRAILB:", int(AL.TRAILB_obs.notna().sum()), "vs", int(SP.TRAILB_obs.notna().sum()))

# ----------------------------------------------------------------------
# ---- helper functions (all standard formulas, written out so each step can be explained)
def welch(x, y):
    """Welch two-sample t: difference of means (x - y), SE, Welch df, 95% CI, t, two-sided p, Cohen d, Hedges g with CI."""
    x = np.asarray(x, float); y = np.asarray(y, float); x = x[~np.isnan(x)]; y = y[~np.isnan(y)]
    n1, n2 = len(x), len(y); m1, m2 = x.mean(), y.mean(); v1, v2 = x.var(ddof=1), y.var(ddof=1)
    se = np.sqrt(v1 / n1 + v2 / n2); df_ = se ** 4 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    t = (m1 - m2) / se; p = 2 * stats.t.sf(abs(t), df_); tc = stats.t.ppf(1 - ALPHA / 2, df_)
    sp = np.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2)); dd = (m1 - m2) / sp
    g = dd * (1 - 3 / (4 * (n1 + n2) - 9)); se_g = np.sqrt((n1 + n2) / (n1 * n2) + g ** 2 / (2 * (n1 + n2)))
    return dict(n1=n1, n2=n2, mean1=m1, mean2=m2, diff=m1 - m2, se=se, df=df_, t=t, p=p, ci_lo=m1 - m2 - tc * se, ci_hi=m1 - m2 + tc * se,
                d=dd, g=g, g_lo=g - 1.96 * se_g, g_hi=g + 1.96 * se_g)
def t_ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x); m = x.mean(); se = x.std(ddof=1) / np.sqrt(n); tc = stats.t.ppf(1 - ALPHA / 2, n - 1)
    return dict(n=n, estimate=m, se=se, ci_lo=m - tc * se, ci_hi=m + tc * se)
def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z ** 2 / n; c = (p + z ** 2 / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return c - h, c + h
def wald(k, n, z=1.96):
    p = k / n; h = z * np.sqrt(p * (1 - p) / n); return p - h, p + h
def newcombe_diff(k1, n1, k2, n2, z=1.96):
    p1, p2 = k1 / n1, k2 / n2; l1, u1 = wilson(k1, n1, z); l2, u2 = wilson(k2, n2, z); dd = p1 - p2
    return dd - np.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), dd + np.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
def two_prop_z(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2; pp = (k1 + k2) / (n1 + n2); se = np.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2)); z = (p1 - p2) / se
    return z, 2 * stats.norm.sf(abs(z))
def holm(pvals):
    p = np.asarray(pvals, float); m = len(p); order = np.argsort(p); adj = np.empty(m); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i]); adj[i] = min(1.0, run)
    return adj
def mde_g(n1, n2, alpha=ALPHA, power=0.80):
    """smallest standardized difference detectable with the given power in a two-sided two-sample comparison"""
    return (stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)) * np.sqrt(1 / n1 + 1 / n2)

# ----------------------------------------------------------------------
x_tb = A.LOGTB.dropna(); y = A.FRONTAL_THK
S = A[A.slow.notna()]
okj = A[["FRONTAL_THK", "TRAILB_obs"]].dropna()
rho_hat = float(okj.corr(method="spearman").iloc[0, 1])
par = pd.DataFrame([
 ("mu_T: mean of log10 TRAILB (geometric mean = 10^mu_T, seconds)", "sample mean of log10 TRAILB", x_tb.mean(), 10 ** x_tb.mean()),
 ("mu_Y: mean frontal cortical thickness (mm)", "sample mean", y.mean(), y.mean()),
 ("pi_imp: proportion with cognitive impairment (NACCUDSD not 1)", "sample proportion", A.impaired.mean(), A.impaired.mean()),
 ("pi_alone: proportion living alone", "sample proportion", (A.NACCLIVS == 1).mean(), (A.NACCLIVS == 1).mean()),
 ("Delta_T = mu_T(alone) - mu_T(spouse/partner)", "difference of sample means of log10 TRAILB", AL.LOGTB.mean() - SP.LOGTB.mean(), 10 ** (AL.LOGTB.mean() - SP.LOGTB.mean())),
 ("Delta_Y = mu_Y(alone) - mu_Y(spouse/partner) (mm)", "difference of sample means", AL.FRONTAL_THK.mean() - SP.FRONTAL_THK.mean(), AL.FRONTAL_THK.mean() - SP.FRONTAL_THK.mean()),
 ("pi_slow(alone) - pi_slow(spouse/partner)", "difference of sample proportions", AL.slow.mean() - SP.slow.mean(), AL.slow.mean() - SP.slow.mean()),
 ("rho_S: Spearman correlation of thickness and TRAILB", "sample Spearman correlation", rho_hat, rho_hat),
], columns=["parameter (population quantity)", "estimator (sample statistic)", "estimate (analysis scale)", "estimate (original scale / ratio)"]).round(4)
save_tab(par, "parameters_estimators"); print(par.to_string(index=False))

# ----------------------------------------------------------------------
pop = A.TRAILB_obs.dropna().values; N = len(pop); sig = pop.std(ddof=0)
popslow = S.slow.values.astype(int); pslow = popslow.mean()
NS = (10, 25, 50, 100, 200); rows_m, rows_p, sample_means = [], [], {}
for n_ in NS:
    mm_ = np.array([pop[rng.choice(N, n_, replace=False)].mean() for _ in range(NREP)]); sample_means[n_] = mm_
    pp_ = np.array([popslow[rng.choice(N, n_, replace=False)].mean() for _ in range(NREP)])
    fpc = np.sqrt((N - n_) / (N - 1))
    rows_m.append({"n": n_, "mean of sample means": mm_.mean(), "empirical SE": mm_.std(ddof=1), "sigma/sqrt(n)": sig / np.sqrt(n_), "x finite-population factor": sig / np.sqrt(n_) * fpc})
    rows_p.append({"n": n_, "mean of sample proportions": pp_.mean(), "empirical SE": pp_.std(ddof=1), "sqrt(p(1-p)/n)": np.sqrt(pslow * (1 - pslow) / n_), "x finite-population factor": np.sqrt(pslow * (1 - pslow) / n_) * fpc})
se_m = pd.DataFrame(rows_m).round(3); se_p = pd.DataFrame(rows_p).round(4)
save_tab(se_m, "sampling_se_mean"); save_tab(se_p, "sampling_se_proportion")
R["pop_mean"] = float(pop.mean()); R["pop_sd"] = float(sig); R["pop_pslow"] = float(pslow)
print("Population (n = %d): mean TRAILB = %.2f s, sigma = %.2f s, P(slow) = %.4f" % (N, pop.mean(), sig, pslow)); print(se_m.to_string(index=False)); print(se_p.to_string(index=False))

# Figure 1: sampling distributions of the mean (n = 10, 50, 200) and SE versus n
fig, axs = plt.subplots(1, 4, figsize=(15, 3.8))
for ax, n_ in zip(axs[:3], (10, 50, 200)):
    mm_ = sample_means[n_]; ax.hist(mm_, bins=40, density=True, color="#4C72B0", alpha=.75, edgecolor="white")
    xs = np.linspace(mm_.min(), mm_.max(), 200); ax.plot(xs, stats.norm.pdf(xs, pop.mean(), sig / np.sqrt(n_) * np.sqrt((N - n_) / (N - 1))), "k-", lw=1.2, label="normal (theory)")
    ax.set_xlabel("Sample mean of TRAILB (s)"); ax.set_ylabel("Density"); ax.set_title(f"n = {n_}: SE = {mm_.std(ddof=1):.1f} s", fontsize=9.5); ax.legend(frameon=False, fontsize=7)
axs[3].loglog(se_m.n, se_m["empirical SE"], "o-", label="empirical SE"); axs[3].loglog(se_m.n, se_m["sigma/sqrt(n)"], "k--", label="sigma / sqrt(n)")
axs[3].set_xlabel("Sample size n"); axs[3].set_ylabel("Standard error of the mean (s)"); axs[3].legend(frameon=False, fontsize=8); axs[3].set_title("SE shrinks like 1/sqrt(n)", fontsize=9.5)
fig.suptitle(f"Figure P3-1. Sampling distribution of the mean TRAILB in {NREP} random samples drawn from the {N} observed values", fontsize=10.5, y=1.03)
savefig(fig, "p3_fig1_sampling_distribution.png")

# ----------------------------------------------------------------------
rows = []
t_thk = t_ci(A.FRONTAL_THK); rows.append({"quantity": "Mean frontal thickness (mm)", "method": "t interval", **t_thk, "lo": t_thk["ci_lo"], "hi": t_thk["ci_hi"]})
t_lg = t_ci(A.LOGTB)
rows.append({"quantity": "Geometric mean TRAILB (s) [back-transformed from log10]", "method": "t interval on log10 scale", "n": t_lg["n"], "estimate": 10 ** t_lg["estimate"], "se": np.nan, "lo": 10 ** t_lg["ci_lo"], "hi": 10 ** t_lg["ci_hi"]})
t_raw = t_ci(A.TRAILB_obs); rows.append({"quantity": "Arithmetic mean TRAILB (s)", "method": "t interval (skewed data, see Step 7)", **t_raw, "lo": t_raw["ci_lo"], "hi": t_raw["ci_hi"]})
for lab, k, n_ in [("Proportion with cognitive impairment", int(A.impaired.sum()), len(A)), ("Proportion living alone", int((A.NACCLIVS == 1).sum()), len(A))]:
    lo, hi = wilson(k, n_); lw, hw = wald(k, n_)
    rows.append({"quantity": lab, "method": "Wilson interval", "n": n_, "estimate": k / n_, "se": np.sqrt(k / n_ * (1 - k / n_) / n_), "lo": lo, "hi": hi, "wald_lo": lw, "wald_hi": hw})
ci1 = pd.DataFrame(rows)[["quantity", "method", "n", "estimate", "se", "lo", "hi", "wald_lo", "wald_hi"]]
ci1["CI half-width / estimate (%)"] = 100 * (ci1.hi - ci1.lo) / 2 / ci1.estimate
save_tab(ci1.round(4), "ci_one_parameter"); print(ci1.round(4).to_string(index=False))
R["ci_one"] = ci1.round(4).to_dict(orient="records")

# ----------------------------------------------------------------------
comp = {}
comp["T1"] = welch(AL.LOGTB, SP.LOGTB)                                   # log10 TRAILB, alone - spouse
comp["T2"] = welch(AL.FRONTAL_THK, SP.FRONTAL_THK)                       # thickness, alone - spouse
comp["T4"] = welch(A.loc[A.impaired == 0, "FRONTAL_THK"], A.loc[A.impaired == 1, "FRONTAL_THK"])   # normal - impaired (C.3)
comp["T5"] = welch(A.loc[A.thin == 1, "LOGTB"], A.loc[A.thin == 0, "LOGTB"])                       # thin - not thin (C.3)
lab = {"T1": "log10 TRAILB: alone - spouse/partner", "T2": "Frontal thickness (mm): alone - spouse/partner",
       "T4": "Frontal thickness (mm): normal cognition - impaired (C.3)", "T5": "log10 TRAILB: thin - not thin frontal cortex (C.3)"}
rows = []
for k, v in comp.items():
    back = k in ("T1", "T5")
    rows.append({"id": k, "comparison": lab[k], "n1": v["n1"], "n2": v["n2"], "mean1": v["mean1"], "mean2": v["mean2"], "difference": v["diff"], "SE": v["se"], "Welch df": v["df"],
                 "95% CI low": v["ci_lo"], "95% CI high": v["ci_hi"], "ratio of geometric means": 10 ** v["diff"] if back else np.nan,
                 "ratio CI low": 10 ** v["ci_lo"] if back else np.nan, "ratio CI high": 10 ** v["ci_hi"] if back else np.nan})
ci2 = pd.DataFrame(rows).round(4); save_tab(ci2, "ci_two_groups_means"); print(ci2.T)
# proportions: slow TRAILB, alone vs spouse/partner
a_, b_ = AL.slow.dropna(), SP.slow.dropna(); k1, n1, k2, n2 = int(a_.sum()), len(a_), int(b_.sum()), len(b_)
nl, nu = newcombe_diff(k1, n1, k2, n2); wl, wu = (k1 / n1 - k2 / n2) - 1.96 * np.sqrt(k1 / n1 * (1 - k1 / n1) / n1 + k2 / n2 * (1 - k2 / n2) / n2), (k1 / n1 - k2 / n2) + 1.96 * np.sqrt(k1 / n1 * (1 - k1 / n1) / n1 + k2 / n2 * (1 - k2 / n2) / n2)
ci_p = pd.DataFrame([{"comparison": "P(slow): alone - spouse/partner", "k1": k1, "n1": n1, "p1": k1 / n1, "k2": k2, "n2": n2, "p2": k2 / n2, "difference": k1 / n1 - k2 / n2,
                      "Newcombe CI low": nl, "Newcombe CI high": nu, "Wald CI low": wl, "Wald CI high": wu}]).round(4)
save_tab(ci_p, "ci_two_proportions"); print(ci_p.T)
R["prop_diff"] = ci_p.iloc[0].to_dict()

# ----------------------------------------------------------------------
# Figure 2: group estimates with 95% confidence intervals (alone vs spouse/partner)
fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.9))
for ax, (var, ttl, back, unit) in zip(axs[:2], [("LOGTB", "(a) Geometric mean TRAILB", True, "seconds"), ("FRONTAL_THK", "(b) Mean frontal thickness", False, "mm")]):
    for i, (g_, dat, colr) in enumerate([("Alone", AL, "#4C72B0"), ("Spouse/partner", SP, "#DD8452")]):
        c = t_ci(dat[var]); est, lo, hi = (10 ** c["estimate"], 10 ** c["ci_lo"], 10 ** c["ci_hi"]) if back else (c["estimate"], c["ci_lo"], c["ci_hi"])
        ax.errorbar(i, est, yerr=[[est - lo], [hi - est]], fmt="o", color=colr, capsize=5, ms=7)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Alone", "Spouse/partner"]); ax.set_xlim(-.6, 1.6); ax.set_ylabel(unit); ax.set_title(ttl, fontsize=9.5)
for i, (g_, k_, n_, colr) in enumerate([("Alone", k1, n1, "#4C72B0"), ("Spouse/partner", k2, n2, "#DD8452")]):
    lo, hi = wilson(k_, n_); axs[2].errorbar(i, k_ / n_, yerr=[[k_ / n_ - lo], [hi - k_ / n_]], fmt="o", color=colr, capsize=5, ms=7)
axs[2].set_xticks([0, 1]); axs[2].set_xticklabels(["Alone", "Spouse/partner"]); axs[2].set_xlim(-.6, 1.6); axs[2].set_ylabel("proportion"); axs[2].set_title("(c) Proportion with slow TRAILB (Wilson)", fontsize=9.5)
fig.suptitle("Figure P3-2. Estimates with 95% confidence intervals: living alone vs living with spouse/partner", fontsize=10.5, y=1.03)
savefig(fig, "p3_fig2_group_cis.png")

# ----------------------------------------------------------------------
# assumption checks (done before interpreting the tests)
chk_rows = []
for tid, (x_, y_, nm) in {"T1": (AL.LOGTB, SP.LOGTB, "log10 TRAILB"), "T2": (AL.FRONTAL_THK, SP.FRONTAL_THK, "thickness"),
                          "T4": (A.loc[A.impaired == 0, "FRONTAL_THK"], A.loc[A.impaired == 1, "FRONTAL_THK"], "thickness"),
                          "T5": (A.loc[A.thin == 1, "LOGTB"], A.loc[A.thin == 0, "LOGTB"], "log10 TRAILB")}.items():
    x_, y_ = x_.dropna(), y_.dropna(); lev = stats.levene(x_, y_, center="median")
    chk_rows.append({"test": tid, "variable": nm, "n1": len(x_), "n2": len(y_), "skewness group 1": stats.skew(x_, bias=False), "skewness group 2": stats.skew(y_, bias=False),
                     "SD ratio (larger/smaller)": max(x_.std(), y_.std()) / min(x_.std(), y_.std()), "Levene (Brown-Forsythe) p": lev.pvalue})
chk = pd.DataFrame(chk_rows).round(3); save_tab(chk, "assumption_checks_two_group"); print(chk.to_string(index=False))

# ----------------------------------------------------------------------
tests = []
def add_test(tid, family, H0, H1, test, stat, df_, p, eff_name, eff, lo, hi, p_sens, sens_name):
    tests.append({"id": tid, "family": family, "H0": H0, "H1": H1, "test": test, "statistic": stat, "df": df_, "p (raw)": p,
                  "effect size": eff_name, "effect": eff, "effect CI low": lo, "effect CI high": hi, "sensitivity test": sens_name, "p (sensitivity)": p_sens})
# T1, T2: Welch (+ sensitivity checks)
r = comp["T1"]; mw = stats.mannwhitneyu(AL.LOGTB.dropna(), SP.LOGTB.dropna(), alternative="two-sided")
add_test("T1", "primary", "mean log10 TRAILB equal (alone vs spouse/partner)", "not equal", "Welch t", r["t"], r["df"], r["p"], "Hedges g (log10 TRAILB)", r["g"], r["g_lo"], r["g_hi"], mw.pvalue, "Mann-Whitney U")
r = comp["T2"]; yu = stats.ttest_ind(AL.FRONTAL_THK, SP.FRONTAL_THK, equal_var=False, trim=0.1)
add_test("T2", "primary", "mean frontal thickness equal (alone vs spouse/partner)", "not equal", "Welch t", r["t"], r["df"], r["p"], "Hedges g (thickness)", r["g"], r["g_lo"], r["g_hi"], yu.pvalue, "Yuen trimmed-mean t (10%)")
# T3: two proportions
z3, p3 = two_prop_z(k1, n1, k2, n2); fe = stats.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])
pa, pb = k1 / n1, k2 / n2; h_cohen = 2 * np.arcsin(np.sqrt(pa)) - 2 * np.arcsin(np.sqrt(pb))
add_test("T3", "secondary", "P(slow TRAILB) equal (alone vs spouse/partner)", "not equal", "two-proportion z", z3, np.nan, p3, "Cohen h", h_cohen, np.nan, np.nan, fe[1], "Fisher exact")
# T4, T5: multimodal
r = comp["T4"]; mw = stats.mannwhitneyu(A.loc[A.impaired == 0, "FRONTAL_THK"], A.loc[A.impaired == 1, "FRONTAL_THK"], alternative="two-sided")
add_test("T4", "multimodal (C.3)", "mean thickness equal (normal cognition vs impaired)", "not equal", "Welch t", r["t"], r["df"], r["p"], "Hedges g (thickness)", r["g"], r["g_lo"], r["g_hi"], mw.pvalue, "Mann-Whitney U")
r = comp["T5"]; mw = stats.mannwhitneyu(A.loc[A.thin == 1, "LOGTB"].dropna(), A.loc[A.thin == 0, "LOGTB"].dropna(), alternative="two-sided")
add_test("T5", "multimodal (C.3)", "mean log10 TRAILB equal (thin vs not thin cortex)", "not equal", "Welch t", r["t"], r["df"], r["p"], "Hedges g (log10 TRAILB)", r["g"], r["g_lo"], r["g_hi"], mw.pvalue, "Mann-Whitney U")
tt = pd.DataFrame(tests)
for c in ["statistic", "df", "p (raw)", "effect", "effect CI low", "effect CI high", "p (sensitivity)"]: tt[c] = tt[c].astype(float)
print(tt[["id", "family", "test", "statistic", "df", "p (raw)", "effect size", "effect", "effect CI low", "effect CI high", "sensitivity test", "p (sensitivity)"]].round(4).to_string(index=False))

# ----------------------------------------------------------------------
def anova_block(data, y, g, order):
    groups = [data.loc[data[g] == k, y].dropna().values for k in order]
    F, p = stats.f_oneway(*groups); k = len(groups); N_ = sum(map(len, groups)); dfb, dfw = k - 1, N_ - k
    grand = np.concatenate(groups).mean(); ssb = sum(len(a) * (a.mean() - grand) ** 2 for a in groups); ssw = sum(((a - a.mean()) ** 2).sum() for a in groups)
    eta2 = ssb / (ssb + ssw); omega2 = (ssb - dfb * ssw / dfw) / (ssb + ssw + ssw / dfw)
    lev = stats.levene(*groups, center="median"); kw = stats.kruskal(*groups); ag = stats.alexandergovern(*groups)
    resid = np.concatenate([a - a.mean() for a in groups]); sds = [a.std(ddof=1) for a in groups]
    tuk = stats.tukey_hsd(*groups); ci = tuk.confidence_interval(); pw = []
    for i in range(k):
        for j in range(i + 1, k):
            pw.append({"group A": order[i], "group B": order[j], "mean A": groups[i].mean(), "mean B": groups[j].mean(), "difference (A - B)": tuk.statistic[i, j],
                       "CI low": ci.low[i, j], "CI high": ci.high[i, j], "Tukey p": tuk.pvalue[i, j]})
    summ = dict(F=F, df_between=dfb, df_within=dfw, p=p, eta2=eta2, omega2=omega2, levene_p=lev.pvalue, sd_ratio=max(sds) / min(sds), kruskal_p=kw.pvalue,
                alexander_govern_p=ag.pvalue, resid_skew=stats.skew(resid), resid_kurt=stats.kurtosis(resid), n_groups=[len(a) for a in groups], means=[a.mean() for a in groups])
    return summ, pd.DataFrame(pw), resid, groups
DXA = A[A.DX.isin(["Normal", "MCI", "Dementia"])].copy(); DXO = ["Normal", "MCI", "Dementia"]
spec = {"T6": (A, "FRONTAL_THK", "LIV_grp", GROUPS, "Frontal thickness by living situation"), "T7": (A, "LOGTB", "LIV_grp", GROUPS, "log10 TRAILB by living situation"),
        "T8": (DXA, "FRONTAL_THK", "DX", DXO, "Frontal thickness by cognitive group (C.4)"), "T9": (DXA, "LOGTB", "DX", DXO, "log10 TRAILB by cognitive group (C.4)")}
an, pwt, resids, grp_data = {}, [], {}, {}
for tid, (dat, yv, gv, order, ttl) in spec.items():
    s_, pw_, res_, grs_ = anova_block(dat, yv, gv, order); an[tid] = s_; resids[tid] = res_; grp_data[tid] = (grs_, order)
    pw_.insert(0, "test", tid); pw_.insert(1, "outcome", ttl); pwt.append(pw_)
at = pd.DataFrame([{"id": k, "analysis": spec[k][4], "groups": " / ".join(f"{o} (n={n})" for o, n in zip(spec[k][3], v["n_groups"])), "F": v["F"], "df": f"{v['df_between']}, {v['df_within']}",
                    "p (ANOVA)": v["p"], "eta-squared": v["eta2"], "omega-squared": v["omega2"], "Levene p": v["levene_p"], "SD ratio": v["sd_ratio"], "Kruskal-Wallis p": v["kruskal_p"],
                    "Alexander-Govern p": v["alexander_govern_p"], "residual skewness": v["resid_skew"], "residual excess kurtosis": v["resid_kurt"]} for k, v in an.items()])
pwt = pd.concat(pwt); save_tab(at.round(4), "anova"); save_tab(pwt.round(4), "anova_tukey_pairwise")
print(at.drop(columns=["groups"]).round(4).to_string(index=False)); print(pwt.round(4).to_string(index=False))
R["anova"] = {k: {kk: (vv if not isinstance(vv, (np.floating,)) else float(vv)) for kk, vv in v.items()} for k, v in an.items()}

# ----------------------------------------------------------------------
# Figure 3: group means with 95% CI (top) and residual Q-Q plots (bottom) for the four ANOVAs
fig, axs = plt.subplots(2, 4, figsize=(15, 6.6))
ttl_short = {"T6": "T6 thickness by living", "T7": "T7 log10 TRAILB by living", "T8": "T8 thickness by cognitive group", "T9": "T9 log10 TRAILB by cognitive group"}
for j, tid in enumerate(["T6", "T7", "T8", "T9"]):
    grs, order = grp_data[tid]; ax = axs[0, j]
    for i, a in enumerate(grs):
        c = t_ci(a); ax.errorbar(i, c["estimate"], yerr=[[c["estimate"] - c["ci_lo"]], [c["ci_hi"] - c["estimate"]]], fmt="o", capsize=4, color="#4C72B0")
    ax.set_xticks(range(len(order))); ax.set_xticklabels([f"{o}\n(n={len(a)})" for o, a in zip(order, grs)], fontsize=7.5); ax.set_ylabel("mm" if "THK" in spec[tid][1] else "log10 seconds")
    ax.set_title(f"{ttl_short[tid]}\nF = {an[tid]['F']:.2f}, p = {an[tid]['p']:.3g}", fontsize=9)
    ax = axs[1, j]; (osm, osr), (sl, ic, r_) = stats.probplot(resids[tid], dist="norm"); ax.plot(osm, osr, "o", ms=2, alpha=.5, color="#4C72B0"); ax.plot(osm, sl * osm + ic, "k-", lw=1)
    ax.set_xlabel("Theoretical quantiles"); ax.set_ylabel("Residual quantiles"); ax.set_title(f"Residual Q-Q, r = {r_:.3f}", fontsize=9)
fig.suptitle("Figure P3-3. One-way ANOVA: group means with 95% CI (top) and residual normal Q-Q plots (bottom)", fontsize=10.5, y=1.0)
savefig(fig, "p3_fig3_anova.png")

# ----------------------------------------------------------------------
def smean(v, axis=-1): return np.mean(v, axis=axis)
def smedian(v, axis=-1): return np.median(v, axis=axis)
def dmean(x, y, axis=-1): return np.mean(x, axis=axis) - np.mean(y, axis=axis)
def dmedian(x, y, axis=-1): return np.median(x, axis=axis) - np.median(y, axis=axis)
def boot(data, stat):
    out = {}
    for m in ("percentile", "BCa"):
        r_ = stats.bootstrap(data, stat, n_resamples=NBOOT, confidence_level=0.95, method=m, vectorized=True, rng=rng)
        out[m] = (float(r_.confidence_interval.low), float(r_.confidence_interval.high)); out["se"] = float(r_.standard_error); out["dist"] = r_.bootstrap_distribution
    return out
tbraw = A.TRAILB_obs.dropna().values; al_raw = AL.TRAILB_obs.dropna().values; sp_raw = SP.TRAILB_obs.dropna().values
brows, bdist = [], {}
# B1 mean TRAILB (skewed, capped)
b = boot((tbraw,), smean); s_ = t_ci(tbraw); bdist["B1"] = (b["dist"], b["BCa"], "Mean TRAILB (s)")
brows.append({"id": "B1", "quantity": "Mean TRAILB (s)", "estimate": tbraw.mean(), "standard method": "t interval", "std lo": s_["ci_lo"], "std hi": s_["ci_hi"], "boot SE": b["se"], "percentile lo": b["percentile"][0], "percentile hi": b["percentile"][1], "BCa lo": b["BCa"][0], "BCa hi": b["BCa"][1]})
# B2 median TRAILB (distribution-free interval for the median as the standard method)
xs = np.sort(tbraw); n_ = len(xs); L = int(stats.binom.ppf(0.025, n_, 0.5)); b = boot((tbraw,), smedian); bdist["B2"] = (b["dist"], b["BCa"], "Median TRAILB (s)")
brows.append({"id": "B2", "quantity": "Median TRAILB (s)", "estimate": np.median(tbraw), "standard method": "distribution-free (binomial) interval", "std lo": xs[L - 1], "std hi": xs[n_ - L], "boot SE": b["se"], "percentile lo": b["percentile"][0], "percentile hi": b["percentile"][1], "BCa lo": b["BCa"][0], "BCa hi": b["BCa"][1]})
# B3 difference in mean TRAILB alone - spouse/partner (raw seconds)
w = welch(al_raw, sp_raw); b = boot((al_raw, sp_raw), dmean); bdist["B3"] = (b["dist"], b["BCa"], "Mean TRAILB difference, alone - spouse/partner (s)")
brows.append({"id": "B3", "quantity": "Mean TRAILB difference alone - spouse/partner (s)", "estimate": w["diff"], "standard method": "Welch interval", "std lo": w["ci_lo"], "std hi": w["ci_hi"], "boot SE": b["se"], "percentile lo": b["percentile"][0], "percentile hi": b["percentile"][1], "BCa lo": b["BCa"][0], "BCa hi": b["BCa"][1]})
# B4 difference in medians (no simple standard interval)
b = boot((al_raw, sp_raw), dmedian); bdist["B4"] = (b["dist"], b["BCa"], "Median TRAILB difference, alone - spouse/partner (s)")
brows.append({"id": "B4", "quantity": "Median TRAILB difference alone - spouse/partner (s)", "estimate": np.median(al_raw) - np.median(sp_raw), "standard method": "none simple", "std lo": np.nan, "std hi": np.nan, "boot SE": b["se"], "percentile lo": b["percentile"][0], "percentile hi": b["percentile"][1], "BCa lo": b["BCa"][0], "BCa hi": b["BCa"][1]})
print(pd.DataFrame(brows).round(3).to_string(index=False))

# ----------------------------------------------------------------------
# ---- C.5: participant-level bootstrap (rows = participants; UDS and MRI values of the same person are resampled together)
J = A[["FRONTAL_THK", "TRAILB_obs", "slow", "thin"]].dropna().reset_index(drop=True); nJ = len(J)
X = J.FRONTAL_THK.values; Yv = J.TRAILB_obs.values; sl = J.slow.values; th = J.thin.values
def chunked(n, B, fn, chunk=500):
    out = np.empty(B); i = 0
    while i < B:
        m = min(chunk, B - i); idx = rng.integers(0, n, size=(m, n)); out[i:i + m] = fn(idx); i += m
    return out
def spearman_rows(idx):
    rx = stats.rankdata(X[idx], axis=1); ry = stats.rankdata(Yv[idx], axis=1); rx = rx - rx.mean(1, keepdims=True); ry = ry - ry.mean(1, keepdims=True)
    return (rx * ry).sum(1) / np.sqrt((rx ** 2).sum(1) * (ry ** 2).sum(1))
def pdiff_rows(idx):
    s_, t_ = sl[idx], th[idx]; return (s_ * t_).sum(1) / t_.sum(1) - (s_ * (1 - t_)).sum(1) / (1 - t_).sum(1)
AA = A.reset_index(drop=True); thk_all = AA.FRONTAL_THK.values; imp_all = AA.impaired.values; nA = len(AA)
def thkdiff_rows(idx):
    v, g_ = thk_all[idx], imp_all[idx]; return (v * (1 - g_)).sum(1) / (1 - g_).sum(1) - (v * g_).sum(1) / g_.sum(1)
est_rho = stats.spearmanr(X, Yv)[0]; est_pd = sl[th == 1].mean() - sl[th == 0].mean(); est_td = AA.FRONTAL_THK[AA.impaired == 0].mean() - AA.FRONTAL_THK[AA.impaired == 1].mean()
d_rho = chunked(nJ, NBOOT, spearman_rows); d_pd = chunked(nJ, NBOOT, pdiff_rows); d_td = chunked(nA, NBOOT, thkdiff_rows)
pct = lambda v: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
# standard intervals
z_ = np.arctanh(est_rho); se_z = np.sqrt(1.06 / (nJ - 3)); std_rho = (np.tanh(z_ - 1.96 * se_z), np.tanh(z_ + 1.96 * se_z))
kk1, nn1, kk2, nn2 = int(sl[th == 1].sum()), int((th == 1).sum()), int(sl[th == 0].sum()), int((th == 0).sum()); std_pd = newcombe_diff(kk1, nn1, kk2, nn2)
std_td = (comp["T4"]["ci_lo"], comp["T4"]["ci_hi"])
crow = []
for cid, q, est, dist, std, meth in [("C5a", "Spearman correlation, thickness vs TRAILB", est_rho, d_rho, std_rho, "Fisher z (Bonett-Wright variance)"),
                                     ("C5b", "P(slow | thin) - P(slow | not thin)", est_pd, d_pd, std_pd, "Newcombe-Wilson interval"),
                                     ("C5c", "Mean thickness, normal cognition - impaired (mm)", est_td, d_td, std_td, "Welch interval")]:
    lo, hi = pct(dist); crow.append({"id": cid, "quantity": q, "estimate": est, "standard method": meth, "std lo": std[0], "std hi": std[1], "boot SE": dist.std(ddof=1), "percentile lo": lo, "percentile hi": hi, "BCa lo": np.nan, "BCa hi": np.nan})
bt_all = pd.DataFrame(brows + crow); bt_all["unit of resampling"] = ["participant"] * len(bt_all)
bt_all["width ratio (bootstrap percentile / standard)"] = (bt_all["percentile hi"] - bt_all["percentile lo"]) / (bt_all["std hi"] - bt_all["std lo"])
save_tab(bt_all.round(4), "bootstrap_vs_standard"); print(bt_all.drop(columns=["unit of resampling"]).round(3).to_string(index=False))
bdist.update({"C5a": (d_rho, None, "Spearman correlation (thickness, TRAILB)"), "C5b": (d_pd, None, "P(slow | thin) - P(slow | not thin)"), "C5c": (d_td, None, "Mean thickness difference, normal - impaired (mm)")})
R["boot_rows"] = bt_all.round(4).to_dict(orient="records")

# ----------------------------------------------------------------------
# Figure 4: bootstrap distributions with 95% percentile intervals
fig, axs = plt.subplots(2, 4, figsize=(15, 6.4)); order = ["B1", "B3", "B4", "B2", "C5a", "C5b", "C5c"]
for ax, k in zip(axs.ravel(), order):
    dist, bca, ttl = bdist[k]; row = bt_all[bt_all.id == k].iloc[0]
    ax.hist(dist, bins=40, color="#8172B2", alpha=.75, edgecolor="white"); ax.axvline(row["percentile lo"], color="k", ls="--", lw=1); ax.axvline(row["percentile hi"], color="k", ls="--", lw=1)
    ax.axvline(row["estimate"], color="#C44E52", lw=1.5); ax.set_title(ttl, fontsize=8.5); ax.set_xlabel("bootstrap values"); ax.set_ylabel("count"); ax.tick_params(labelsize=7.5)
axs.ravel()[-1].axis("off")
fig.suptitle(f"Figure P3-4. Bootstrap distributions ({NBOOT} resamples of participants): estimate (red) and 95% percentile interval (dashed)", fontsize=10.5, y=1.0)
savefig(fig, "p3_fig4_bootstrap.png")

# ----------------------------------------------------------------------
# add the ANOVA tests to the table of tests, then Holm adjustment over all nine tests
for tid in ["T6", "T7", "T8", "T9"]:
    v = an[tid]
    tests.append({"id": tid, "family": "ANOVA" + (" (C.4)" if tid in ("T8", "T9") else ""), "H0": "all group means equal", "H1": "at least one group mean differs", "test": "one-way ANOVA",
                  "statistic": v["F"], "df": np.nan, "p (raw)": v["p"], "effect size": "eta-squared", "effect": v["eta2"], "effect CI low": np.nan, "effect CI high": np.nan,
                  "sensitivity test": "Kruskal-Wallis", "p (sensitivity)": v["kruskal_p"]})
tt = pd.DataFrame(tests)
for c in ["statistic", "df", "p (raw)", "effect", "effect CI low", "effect CI high", "p (sensitivity)"]: tt[c] = tt[c].astype(float)
tt["p (Holm, 9 tests)"] = holm(tt["p (raw)"].values)
tt["decision (raw p < 0.05)"] = np.where(tt["p (raw)"] < ALPHA, "reject H0", "do not reject H0")
tt["decision (Holm)"] = np.where(tt["p (Holm, 9 tests)"] < ALPHA, "reject H0", "do not reject H0")
save_tab(tt.round(5), "all_tests"); print(tt[["id", "family", "test", "statistic", "p (raw)", "p (Holm, 9 tests)", "effect size", "effect", "p (sensitivity)", "decision (raw p < 0.05)", "decision (Holm)"]].round(4).to_string(index=False))
R["tests"] = tt.round(5).to_dict(orient="records")

# ----------------------------------------------------------------------
def magnitude(g):
    a = abs(g); return "negligible" if a < 0.2 else "small" if a < 0.5 else "medium" if a < 0.8 else "large"
er = []
for k, nm, unit in [("T1", "log10 TRAILB: alone - spouse/partner", "ratio of geometric means"), ("T2", "thickness: alone - spouse/partner", "mm"),
                    ("T4", "thickness: normal - impaired", "mm"), ("T5", "log10 TRAILB: thin - not thin cortex", "ratio of geometric means")]:
    v = comp[k]; m = mde_g(v["n1"], v["n2"])
    pooled = v["diff"] / v["d"]                                  # pooled SD (analysis scale)
    ratio = k in ("T1", "T5")
    er.append({"id": k, "comparison": nm, "n1": v["n1"], "n2": v["n2"], "difference (original scale)": 10 ** v["diff"] if ratio else v["diff"], "unit": unit,
               "95% CI low": 10 ** v["ci_lo"] if ratio else v["ci_lo"], "95% CI high": 10 ** v["ci_hi"] if ratio else v["ci_hi"], "Hedges g": v["g"], "g CI low": v["g_lo"], "g CI high": v["g_hi"],
               "magnitude": magnitude(v["g"]), "minimum detectable g (80% power)": m, "minimum detectable difference": 10 ** (m * pooled) if ratio else m * pooled, "p (raw)": v["p"]})
er = pd.DataFrame(er); save_tab(er.round(4), "effect_sizes"); print(er.round(3).to_string(index=False))
# proportions: risk difference, relative risk, odds ratio for slow TRAILB (alone vs spouse/partner)
rr = (k1 / n1) / (k2 / n2); orr = (k1 * (n2 - k2)) / ((n1 - k1) * k2)
print(f"slow TRAILB: risk difference = {k1/n1-k2/n2:.3f}, relative risk = {rr:.2f}, odds ratio = {orr:.2f}, Cohen h = {h_cohen:.3f}")
R.update(rr=rr, orr=orr, h=h_cohen)

# Figure 5: forest plot of standardised effects
fig, ax = plt.subplots(figsize=(7.6, 3.6)); yy = np.arange(len(er))[::-1]
ax.axvspan(-0.2, 0.2, color="#E8E8E8", label="negligible (|g| < 0.2)")
ax.errorbar(er["Hedges g"], yy, xerr=[er["Hedges g"] - er["g CI low"], er["g CI high"] - er["Hedges g"]], fmt="o", color="#4C72B0", capsize=4)
ax.axvline(0, color="k", lw=0.8); ax.set_yticks(yy); ax.set_yticklabels(er.comparison, fontsize=8); ax.set_xlabel("Hedges g (standardised mean difference) with 95% CI"); ax.legend(frameon=False, fontsize=8, loc="upper right")
ax.set_title("Figure P3-5. Standardised effect sizes of the four two-group comparisons")
savefig(fig, "p3_fig5_effect_sizes.png")

# ----------------------------------------------------------------------
def _c(o):
    if isinstance(o, dict): return {str(k): _c(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_c(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return o
with open(TAB / "p3_key_numbers.json", "w") as f: json.dump(_c(R), f, indent=1, default=str)
print("tables:", len(list(TAB.glob("p3_table_*.csv"))), "| figures:", len(list(FIG.glob("p3_fig*.png"))))
