# -*- coding: utf-8 -*-
"""Builds reports/phase3/phase3_report.tex from the Phase 3 tables and figures (run src/run_phase3.py first).
Then:  cd reports/phase3 && pdflatex phase3_report.tex   (twice).  Edit STUDENT below; the text can be edited here or in the .tex file."""
import re, json
from pathlib import Path
import pandas as pd

STUDENT = "Hasti Mirshamsi, student ID 403100281"
ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "reports" / "phase3" / "tables"
T = lambda n: pd.read_csv(TAB / f"p3_table_{n}.csv")
R = json.load(open(TAB / "p3_key_numbers.json"))
out = []

# ------------------------------------------------------------ markup -> LaTeX (safe in OT1 and T1 encodings)
SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
def esc(s):
    s = s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace(">=", "\x01GE\x01").replace("<=", "\x01LE\x01")
    s = s.replace("<", "\x01LT\x01").replace(">", "\x01GT\x01").replace("|", "\x01BAR\x01")
    res = []
    for p in re.split(r"(https?://[^\s,;)]+)", s):
        if p.startswith("http"): res.append(r"\url{" + p.rstrip(".") + "}" + ("." if p.endswith(".") else "")); continue
        res.append("".join(SPECIAL.get(ch, ch) for ch in p).replace("_", r"\_\allowbreak{}"))
    return ("".join(res).replace("\x01GE\x01", r"$\geq$").replace("\x01LE\x01", r"$\leq$").replace("\x01LT\x01", r"$<$")
            .replace("\x01GT\x01", r"$>$").replace("\x01BAR\x01", r"$\vert$"))
TAGS = {"<b>": r"\textbf{", "</b>": "}", "<i>": r"\textit{", "</i>": "}", "</font>": "}", "<super>": r"\textsuperscript{", "</super>": "}"}
def conv(s):
    r = []
    for tok in re.split(r"(</?(?:b|i|super|font[^>]*)>)", str(s)):
        if re.fullmatch(r"</?(?:b|i|super|font[^>]*)>", tok) and (tok in TAGS or tok.startswith("<font")): r.append(r"\texttt{" if tok.startswith("<font") else TAGS[tok])
        else: r.append(esc(tok))
    return "".join(r)
def P(t): out.append(conv(t) + "\n")
def H(t): out.append(r"\section*{" + conv(t) + "}\n")
def fmt(v, nd=3):
    if isinstance(v, float):
        if v != v: return "-"
        if v == int(v) and abs(v) < 1e6: return str(int(v))
        return f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return str(v)
AVAIL = 17.0
def tbl(df, widths, caption, nd=3):
    n = len(df.columns); w = list(widths); pad = n * (2 * 2 / 28.45 + 0.03); k = min(1.0, (AVAIL - pad) / sum(w)); w = [round(x * k, 2) for x in w]
    spec = "|" + "|".join(r">{\raggedright\arraybackslash}p{%.2fcm}" % x for x in w) + "|"
    hdr = " & ".join(r"\textbf{" + conv(c) + "}" for c in df.columns) + r" \\ \hline"
    rows = "\n".join(" & ".join(conv(fmt(v, nd)) for v in r.values) + r" \\ \hline" for _, r in df.iterrows())
    out.append("\\begin{table}[H]\\centering\n{\\scriptsize\\setlength{\\tabcolsep}{2pt}\n\\begin{tabular}{" + spec + "}\n\\hline\n\\rowcolor{hdr}" + hdr + "\n" + rows +
               "\n\\end{tabular}}\n\\par\\smallskip\n{\\small\\textit{" + conv(caption) + "}}\n\\end{table}\n")
def fig(name, w, caption):
    out.append("\\begin{figure}[H]\\centering\n\\includegraphics[width=%.1fcm]{../../figures/%s}\\par\\smallskip\n{\\small\\textit{%s}}\n\\end{figure}\n" % (min(w, AVAIL), name, conv(caption)))
def fp(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"
def ci(lo, hi, nd=3): return f"({lo:.{nd}f}, {hi:.{nd}f})"

# ------------------------------------------------------------ tables
par, sem, sep = T("parameters_estimators"), T("sampling_se_mean"), T("sampling_se_proportion")
c1, c2, cp, chk = T("ci_one_parameter"), T("ci_two_groups_means"), T("ci_two_proportions"), T("assumption_checks_two_group")
tests, an, tuk, bt, es = T("all_tests"), T("anova"), T("anova_tukey_pairwise"), T("bootstrap_vs_standard"), T("effect_sizes")

# ------------------------------------------------------------ body
out.append(r"\begin{center}{\LARGE\bfseries Phase 3 Report: Sampling, Estimation and Statistical Inference}\end{center}" + "\n")
P("<b>Living situation, executive function and frontal cortical thickness in older adults: inference on an NACC subset (UDS + MRI)</b>")
P(f"Statistics Project, Fall 1405 (2026) | Track C (NACC, MRI + UDS) | Phase 3 | {STUDENT}")
P("<b>Aim.</b> Phases 1 and 2 described the data and translated it into probabilities. Here we move from the sample to statements about the population it represents: estimators, standard errors, confidence intervals, hypothesis tests, ANOVA and bootstrap intervals, always with effect sizes. "
  "The confirmatory question of the project card is: <i>is living situation (<font face='Courier'>NACCLIVS</font>) associated with executive function (<font face='Courier'>TRAILB</font>) and with frontal cortical thickness?</i> "
  "Its primary contrast, fixed in advance, is <b>living alone versus living with a spouse/partner</b>. All other analyses are labelled secondary or multimodal.")

H("1. Data, sample and independence of observations (C.1)")
P("We use the linked UDS and MRI files and the analytic sample A of Phases 1-2: participants aged 65 or older with a valid living situation (n = 861). TRAILB is the observed time (whole seconds, 1-300 s); because it is strongly right-skewed it is analysed on the <b>log10 scale</b> (a difference of log10 values is the logarithm of a ratio of geometric means). "
  "Frontal thickness (<font face='Courier'>FRONTAL_THK</font>, mm) is the mean of six frontal regional values. "
  "<b>Independent observation per participant (C.1):</b> each participant has exactly one record in both files, so every test and interval below uses one independent observation per person; no participant enters a comparison twice, and the groups compared (for example alone versus spouse/partner) contain <i>different</i> participants, i.e. independent samples (not paired). "
  "The participants are volunteers in research centres, not a random sample, so inference describes \"participants of this kind\" and relies on the assumption that the sample behaves like a random sample from that population.")
P("Sample sizes: 195 living alone (185 with an observed TRAILB) and 574 living with a spouse/partner (529 with TRAILB); 56 with a relative/friend and 36 in a group (50 and 34 with TRAILB). The two small groups are analysed only in the four-group ANOVA.")

H("2. Parameters and estimators (task 1)")
tbl(par.rename(columns={"estimate (analysis scale)": "estimate (analysis scale)", "estimate (original scale / ratio)": "original scale / ratio"}), [6.0, 4.0, 2.4, 2.8],
    "Table 1. Population parameters of interest, the sample statistic used as estimator, and the estimate in sample A.", nd=4)
P("For example, the parameter mu_T is the mean of log10 TRAILB in the population of participants of this kind; its estimator is the sample mean of log10 TRAILB (1.950, i.e. a geometric mean of 89.0 s). "
  "The difference of two sample means estimates the difference of the population means; for log10 values it estimates the log of the ratio of geometric means (ratio 1.019 for alone versus spouse/partner).")

H("3. Sampling distribution and standard error (task 2)")
P("To show how an estimate varies from sample to sample we treat the 798 observed TRAILB values as a small finite population and draw 5,000 random samples of each size n (without replacement, seed 1405). "
  "The sample mean changes from sample to sample; the standard deviation of these sample means is the <b>standard error (SE)</b>.")
tbl(sem, [1.2, 3.5, 2.6, 2.8, 4.0], "Table 2a. Standard error of the sample mean TRAILB (s): simulated against sigma/sqrt(n), with and without the finite-population correction.", nd=3)
tbl(sep, [1.2, 3.8, 2.6, 2.8, 4.0], "Table 2b. Standard error of the sample proportion of slow TRAILB (population proportion 0.2506).", nd=4)
fig("p3_fig1_sampling_distribution.png", 17, "Figure 1. Simulated sampling distributions of the mean TRAILB for n = 10, 50 and 200 (with the normal curve predicted by theory) and the standard error as a function of n.")
P("The average of the simulated sample means (about 102.2-102.8 s) equals the population mean of 102.3 s, so the sample mean is an unbiased estimator. The simulated SE (for example 8.7 s for n = 50) matches sigma/sqrt(n) = 8.98 s once the finite-population factor is applied (8.70 s); it falls by a factor close to two when n is multiplied by four (8.7 s for n = 50, 3.9 s for n = 200). "
  "The SE is <b>not</b> the standard deviation of TRAILB itself (63.5 s): it is the standard deviation of the <i>estimate</i> and measures how precisely a sample of that size determines the mean. The right-skewed distribution of single TRAILB values (Phase 2) becomes approximately normal for the sample mean when n is about 50 or more (central limit theorem), which is why t-based intervals work well with 100+ observations per group. "
  "For the proportion of slow TRAILB the simulated SE is 0.059 for n = 50 against the formula 0.061 (0.059 with the finite-population correction).")

H("4. Confidence intervals for one parameter; UDS score and MRI index (task 3 and C.2)")
c1t = pd.DataFrame({"quantity": c1.quantity, "method": c1.method, "n": c1.n, "estimate": c1.estimate, "95% CI": [ci(a, b) for a, b in zip(c1.lo, c1.hi)], "half-width / estimate (%)": c1["CI half-width / estimate (%)"].round(1)})
tbl(c1t, [5.6, 3.8, 1.0, 1.7, 2.8, 2.1], "Table 3. 95% confidence intervals for one parameter. TRAILB is analysed on the log10 scale and back-transformed to a geometric mean.", nd=4)
P("<b>Interpretation (frequentist).</b> The 95% interval for the mean frontal thickness is 2.371 to 2.388 mm. This does <i>not</i> mean that the mean has a 95% probability of lying in this interval: the true mean is a fixed number. It means that the procedure (draw a sample, compute the t-interval) produces intervals that contain the true mean in about 95% of repeated samples under the same conditions; this particular interval is one realisation. "
  "In the same way the geometric mean TRAILB is estimated as 89.0 s (95% CI 86.0 to 92.1 s), the proportion of participants with cognitive impairment as 34.5% (Wilson 95% CI 31.4% to 37.7%) and the proportion living alone as 22.6% (20.0% to 25.6%).")
P("<b>UDS score versus MRI index (C.2).</b> The two intervals live on different scales (seconds versus millimetres) and have different uncertainty. The CI half-width is 0.35% of the estimate for thickness but 3.5% for the geometric mean TRAILB, about ten times larger in relative terms, because TRAILB varies far more between people (SD/mean = 62% against 5%) and the sample for TRAILB is smaller (798 against 861). "
  "Thickness is therefore estimated much more precisely, in relative terms, than TRAILB from the same number of participants. The arithmetic mean TRAILB (102.3 s, CI 97.9 to 106.8 s) is pulled up by the long right tail and the 300 s limit; the geometric mean is the better summary of a typical participant.")

H("5. Comparing two groups: confidence intervals (task 4)")
P("Alone (n = 195) and spouse/partner (n = 574) are different participants, so the data are <b>independent samples</b>, not paired measurements; a Welch interval (no equal-variance assumption) is used. Two multimodal comparisons (C.3) use groups defined in one modality and an outcome from the other: thickness in normal-cognition versus impaired participants (UDS groups, MRI outcome), and TRAILB in participants with versus without a thin frontal cortex (MRI groups, UDS outcome).")
c2t = pd.DataFrame({"id": c2["id"], "comparison": c2.comparison, "n1 / n2": [f"{int(a)} / {int(b)}" for a, b in zip(c2.n1, c2.n2)], "difference (analysis scale)": c2.difference,
                    "95% CI": [ci(a, b, 4) for a, b in zip(c2["95% CI low"], c2["95% CI high"])],
                    "ratio of geometric means (95% CI)": [f"{r:.3f} {ci(a, b)}" if r == r else "-" for r, a, b in zip(c2["ratio of geometric means"], c2["ratio CI low"], c2["ratio CI high"])]})
tbl(c2t, [0.9, 5.0, 1.8, 2.3, 3.0, 3.6], "Table 4. Welch confidence intervals for differences of means (log10 TRAILB in log10 units; thickness in mm).", nd=4)
r_ = cp.iloc[0]
tbl(pd.DataFrame({"comparison": [r_.comparison], "alone": [f"{int(r_.k1)}/{int(r_.n1)} = {r_.p1:.3f}"], "spouse/partner": [f"{int(r_.k2)}/{int(r_.n2)} = {r_.p2:.3f}"], "difference": [r_.difference],
                  "Newcombe 95% CI": [ci(r_["Newcombe CI low"], r_["Newcombe CI high"])], "Wald 95% CI": [ci(r_["Wald CI low"], r_["Wald CI high"])]}), [4.0, 2.6, 2.6, 1.8, 3.0, 3.0],
    "Table 5. Difference of two proportions (slow TRAILB), alone minus spouse/partner.", nd=3)
fig("p3_fig2_group_cis.png", 16, "Figure 2. Group estimates with 95% confidence intervals for living alone and living with a spouse/partner (y-axes do not start at zero because the position of the interval, not a bar length, carries the information).")
P("Participants living alone had a geometric mean TRAILB that was 1.9% higher than those living with a spouse/partner (ratio 1.019, 95% CI 0.940 to 1.104): the data are compatible with anything from a 6% shorter to a 10% longer typical time. Mean frontal thickness differed by 0.008 mm (95% CI -0.010 to 0.027 mm), i.e. at most about 1% of the mean thickness either way. "
  "The proportion of slow TRAILB was 1.7 percentage points lower among those living alone (95% CI -8.3 to +5.7 points). All three intervals contain zero (or ratio 1). Participants with a normal cognition had 0.037 mm thicker frontal cortex than impaired participants (95% CI 0.018 to 0.057 mm), and participants with a thin frontal cortex had a 10% longer geometric mean TRAILB (ratio 1.10, 95% CI 1.01 to 1.20).")

H("6. Hypothesis tests (tasks 5 and 6, C.3)")
P("<b>Everything was fixed before computing p-values:</b> significance level alpha = 0.05, two-sided tests, null and alternative hypotheses, and assumptions. The decision rule is: reject H0 if p &lt; 0.05; otherwise <i>do not reject</i> H0 (which is not the same as showing that H0 is true).")
hyp = pd.DataFrame([
 ("T1 (primary)", "mean log10 TRAILB equal in alone and spouse/partner groups", "not equal", "Welch t", "independent participants; log10 TRAILB roughly symmetric (n large); unequal variances allowed"),
 ("T2 (primary)", "mean frontal thickness equal in the two groups", "not equal", "Welch t", "as T1; outliers checked with trimmed and rank-based tests"),
 ("T3 (secondary)", "P(slow TRAILB) equal in the two groups", "not equal", "two-proportion z", "independent participants; expected counts >= 5"),
 ("T4 (multimodal, C.3)", "mean thickness equal in normal-cognition and impaired participants", "not equal", "Welch t", "as T1"),
 ("T5 (multimodal, C.3)", "mean log10 TRAILB equal with and without a thin frontal cortex", "not equal", "Welch t", "as T1"),
 ("T6-T9 (ANOVA, Section 7)", "all group means equal", "at least one differs", "one-way ANOVA", "independent observations; residuals roughly normal; equal variances (checked)")],
 columns=["test", "H0", "H1", "method", "assumptions"])
tbl(hyp, [3.0, 5.6, 2.2, 2.0, 4.8], "Table 6. Hypotheses, tests and assumptions (specified before computing any p-value).")
chk2 = chk.rename(columns={"skewness group 1": "skew. group 1", "skewness group 2": "skew. group 2", "SD ratio (larger/smaller)": "SD ratio", "Levene (Brown-Forsythe) p": "Levene p"})
tbl(chk2, [1.0, 2.4, 1.0, 1.0, 2.0, 2.0, 1.8, 2.0], "Table 7. Assumption checks for the two-group tests: sample sizes, skewness within groups, ratio of standard deviations and Levene (Brown-Forsythe) test of equal variances.", nd=3)
P("The log10 scale makes TRAILB roughly symmetric (skewness 0.7-0.9), the SD ratios are small, and the groups are large, so the Welch t-test is appropriate for T1 and T5. Thickness has a long lower tail caused by a few implausibly thin values (skewness -3 in some groups); with hundreds of observations per group the t-test remains valid by the central limit theorem, but we also report a trimmed-mean and a rank-based test as checks. "
  "Variances differ somewhat for T4 and T5 (Levene p = 0.005 and 0.010), which is why Welch's test (no equal-variance assumption) is used throughout.")
te = tests.copy()
tet = pd.DataFrame({"id": te["id"], "family": te["family"], "test": te["test"], "statistic": te["statistic"].round(3), "df": te["df"].round(1), "p (raw)": [fp(p) for p in te["p (raw)"]],
                    "p (Holm)": [fp(p) for p in te["p (Holm, 9 tests)"]], "effect size": te["effect size"], "effect": te["effect"].round(3),
                    "check: p": [f"{fp(p)} ({s})" for p, s in zip(te["p (sensitivity)"], te["sensitivity test"])], "decision (Holm)": te["decision (Holm)"]})
tbl(tet, [0.8, 2.0, 1.7, 1.3, 1.1, 1.2, 1.2, 2.2, 1.1, 3.3, 1.8], "Table 8. All nine tests: statistic, p-values (raw and Holm-adjusted over the nine tests), effect size, sensitivity check and decision.", nd=3)
P("<b>How to read a p-value (task 6).</b> For T1, p = 0.649 means: <i>if</i> living alone and living with a spouse/partner had exactly the same mean log10 TRAILB in the population and the assumptions hold, then random samples of these sizes would give a difference at least as large as the observed one (a ratio of geometric means of 1.019, in either direction) in about 65% of the cases. This is entirely ordinary, so the data give no evidence against H0. "
  "It is <b>not</b> the probability that H0 is true, and it does not prove that there is no difference: the confidence interval (ratio 0.940 to 1.104) shows which differences remain plausible. Similarly, for T4 p = 0.0002 means that a difference in mean thickness as large as 0.037 mm would be very unusual if normal-cognition and impaired participants had the same mean; it says nothing about how <i>large</i> the difference is, which is measured by the effect size (Section 9).")
P("<b>Results.</b> The two primary tests do not reject H0: living alone versus with a spouse/partner shows no detectable difference in TRAILB (T1: t = 0.46, df = 351, p = 0.649; Mann-Whitney check p = 0.368) or in frontal thickness (T2: t = 0.88, df = 416, p = 0.381; trimmed-mean check p = 0.739), nor in the proportion of slow TRAILB (T3: z = -0.46, p = 0.647). "
  "The multimodal test T4 rejects H0 even after Holm correction (thickness is lower in impaired participants: t = 3.74, df = 432, p = 0.0002, Holm p = 0.0015, rank-based check p = 0.002). "
  "T5 (TRAILB longer with a thin frontal cortex) has a raw p of 0.029 but a Holm-adjusted p of 0.174 and a rank-based check of p = 0.081, so this finding is fragile and is reported as <i>suggestive, not confirmed</i>. "
  "With nine tests, about one false rejection is expected at alpha = 0.05 if all null hypotheses were true, which is why the Holm-adjusted column is shown; the primary conclusions do not depend on it.")

H("7. Analysis of variance (task 8 and C.4)")
P("ANOVA tests whether <i>all</i> group means are equal; a significant F says that at least one differs but not <i>where</i>, which is why Tukey HSD pairwise comparisons (with simultaneous confidence intervals) follow. T6 and T7 compare the four living situations (main question); T8 and T9 compare the three cognitive groups normal, MCI and dementia (C.4; the six participants of the impaired-not-MCI group are not analysed). The effect size is eta-squared.")
ant = pd.DataFrame({"id": an["id"], "analysis": an.analysis, "F": an.F.round(2), "df": an.df, "p": [fp(p) for p in an["p (ANOVA)"]], "eta-squared": an["eta-squared"].round(3),
                    "Levene p": [fp(p) for p in an["Levene p"]], "SD ratio": an["SD ratio"].round(2), "Kruskal-Wallis p": [fp(p) for p in an["Kruskal-Wallis p"]], "Alexander-Govern p": [fp(p) for p in an["Alexander-Govern p"]],
                    "resid. skew / kurtosis": [f"{a:.2f} / {b:.1f}" for a, b in zip(an["residual skewness"], an["residual excess kurtosis"])]})
tbl(ant, [0.8, 4.2, 1.1, 1.2, 1.1, 1.3, 1.2, 1.1, 1.6, 1.6, 2.1], "Table 9. One-way ANOVA with assumption checks (Levene equal-variance test, residual shape) and distribution-free / unequal-variance checks.", nd=3)
tkt = pd.DataFrame({"test": tuk.test, "A": tuk["group A"], "B": tuk["group B"], "difference A - B": tuk["difference (A - B)"].round(4), "95% CI": [ci(a, b, 4) for a, b in zip(tuk["CI low"], tuk["CI high"])], "Tukey p": [fp(p) for p in tuk["Tukey p"]]})
tbl(tkt, [1.0, 3.0, 3.0, 2.8, 3.8, 1.8], "Table 10. Tukey HSD pairwise comparisons (thickness in mm; log10 TRAILB in log10 seconds). T6-T7: living situation; T8-T9: cognitive group.", nd=4)
fig("p3_fig3_anova.png", 17, "Figure 3. Group means with 95% confidence intervals (top) and normal Q-Q plots of the ANOVA residuals (bottom).")
P("<b>Living situation (main question).</b> Neither thickness (T6: F(3, 857) = 0.61, p = 0.612, eta-squared = 0.002) nor log10 TRAILB (T7: F(3, 794) = 2.24, p = 0.082, eta-squared = 0.008) differs significantly across the four living situations, and no Tukey pairwise interval excludes zero. The two small groups have somewhat longer TRAILB times (log10 difference about 0.06 to 0.07, i.e. 15% longer), but with 50 and 34 participants the intervals are wide. "
  "For T7 the rank-based Kruskal-Wallis test gives p = 0.017 while the ANOVA and the unequal-variance Alexander-Govern test give 0.082 and 0.062: the evidence is borderline and depends on the method, because TRAILB is skewed and capped at 300 s. After Holm correction (p = 0.41) it does not stand, and it would need confirmation; it is not evidence that living alone matters, as the alone group does not differ from the spouse/partner group.")
P("<b>Cognitive groups (C.4).</b> Thickness differs across normal, MCI and dementia (T8: F(2, 852) = 13.1, p < 0.001, eta-squared = 0.030): it is 0.026 mm lower in MCI (95% CI 0.002 to 0.049) and 0.068 mm lower in dementia (0.035 to 0.101) than in normal cognition, and 0.042 mm lower in dementia than in MCI (0.006 to 0.079). Log10 TRAILB differs strongly (T9: F(2, 789) = 126.1, p < 0.001, eta-squared = 0.242): the geometric mean TRAILB is 41% longer in MCI and 2.3 times longer in dementia than with normal cognition, and every pair differs. "
  "<b>Overall versus where:</b> the F-test says that the groups are not all equal; the Tukey intervals show that all three pairs differ. <b>Assumptions:</b> variances are unequal for T8 and T9 (Levene p = 0.025 and < 0.001, SD ratio 1.6 and 1.4), residuals for thickness have heavy tails because of the few implausibly thin values (kurtosis 22), and TRAILB could be obtained in only 60 of the 88 participants with dementia. The Kruskal-Wallis and Alexander-Govern tests agree (p < 0.001), so the conclusion does not depend on the assumptions, but the TRAILB comparison involves a selected subset of the dementia group, which probably understates the difference.")

H("8. Bootstrap confidence intervals (task 7 and C.5)")
P("The bootstrap approximates the sampling distribution of a statistic by drawing 10,000 samples with replacement from the observed participants (seed 1405). It is useful when a formula is unreliable (skewed data, medians). "
  "<b>C.5:</b> for the multimodal quantities the unit of resampling is the <b>participant</b>: entire rows are drawn, so the UDS values (TRAILB, diagnosis) and the MRI values (thickness) of the same person are always resampled together and never separately.")
btt = pd.DataFrame({"id": bt["id"], "quantity": bt.quantity, "estimate": bt.estimate.round(3), "standard method": bt["standard method"],
                    "standard 95% CI": [ci(a, b, 3) if a == a else "-" for a, b in zip(bt["std lo"], bt["std hi"])],
                    "bootstrap percentile 95% CI": [ci(a, b, 3) for a, b in zip(bt["percentile lo"], bt["percentile hi"])],
                    "bootstrap BCa 95% CI": [ci(a, b, 3) if a == a else "-" for a, b in zip(bt["BCa lo"], bt["BCa hi"])], "boot. SE": bt["boot SE"].round(3)})
tbl(btt, [0.9, 4.6, 1.4, 3.0, 2.4, 2.6, 2.4, 1.2], "Table 11. Bootstrap intervals compared with the standard method (B1-B4: participants resampled within groups; C5a-C5c: whole participants resampled with UDS and MRI values together).", nd=3)
fig("p3_fig4_bootstrap.png", 17, "Figure 4. Bootstrap distributions of the estimates (10,000 resamples of participants): the estimate (red line) and the 95% percentile interval (dashed lines).")
P("The bootstrap and the standard intervals agree very closely here (the widths differ by less than 1% where a standard interval exists). The reason is the sample size: with hundreds of participants per group, the sampling distribution of means, proportions and correlations is nearly normal and symmetric even though single TRAILB values are skewed, so the t-interval and the percentile bootstrap give the same answer. "
  "For the arithmetic mean TRAILB (102.3 s) the t-interval is 97.9 to 106.8 s and the BCa interval 98.2 to 106.9 s. The median TRAILB (82 s) has the interval 79 to 86 s with both methods. The difference in median TRAILB between participants living alone and with a spouse/partner is 6 s with a bootstrap interval of -3 to 14 s (BCa -2 to 15 s), which contains zero, consistent with T1; no simple formula exists for this interval, which is exactly where the bootstrap is useful. "
  "The participant-level intervals for multimodal quantities are: Spearman correlation between thickness and TRAILB -0.099 (bootstrap -0.168 to -0.028, so it excludes zero but is weak); difference in the probability of a slow TRAILB between participants with and without a thin cortex 9.0 percentage points (1.8 to 16.5); and mean thickness 0.037 mm higher in normal-cognition than in impaired participants (0.018 to 0.058 mm). In every case the unit resampled is the participant.")

H("9. Effect sizes and practical importance (task 9)")
P("A small p-value only says that a difference is unlikely to be pure chance; the effect size says how large it is. Hedges' g is the mean difference in standard-deviation units (conventional labels: below 0.2 negligible, 0.2-0.5 small, 0.5-0.8 medium, above 0.8 large); eta-squared is the share of variance explained by group. The <i>minimum detectable</i> g is the smallest standardised difference the two groups could detect with 80% power at alpha = 0.05, which helps to read non-significant results.")
est = pd.DataFrame({"id": es["id"], "comparison": es.comparison, "difference (95% CI)": [f"{d:.3f} {ci(a, b)}" for d, a, b in zip(es["difference (original scale)"], es["95% CI low"], es["95% CI high"])], "unit": es.unit,
                    "Hedges g (95% CI)": [f"{g:.2f} {ci(a, b, 2)}" for g, a, b in zip(es["Hedges g"], es["g CI low"], es["g CI high"])], "magnitude": es.magnitude,
                    "minimum detectable g": es["minimum detectable g (80% power)"].round(2), "minimum detectable difference": es["minimum detectable difference"].round(3)})
tbl(est, [0.8, 4.4, 3.4, 2.4, 3.0, 1.6, 1.5, 1.7], "Table 12. Effect sizes of the four two-group comparisons and the smallest difference detectable with 80% power.", nd=3)
fig("p3_fig5_effect_sizes.png", 11.5, "Figure 5. Hedges g with 95% confidence intervals; the grey band marks negligible effects (|g| < 0.2).")
P("<b>Alone versus spouse/partner.</b> The effects are negligible (TRAILB: g = 0.04, 95% CI -0.13 to 0.20; thickness: g = 0.07, -0.10 to 0.23; proportion of slow TRAILB: risk difference -1.7 points, relative risk 0.93, odds ratio 0.91, Cohen's h = -0.04). The groups could have detected a standardised difference of about 0.24 (ratio of geometric means 1.13, or 0.029 mm of thickness) with 80% power, so differences smaller than that cannot be excluded, but the confidence intervals show that large differences are implausible. "
  "<b>Thickness and cognitive status (T4):</b> g = 0.30 (a <i>small</i> effect): normal-cognition participants have a 0.037 mm thicker cortex, about 1.6% of the mean thickness; the very small p-value (0.0002) reflects the sample size and not a large difference. <b>T5</b> is a negligible-to-small effect (g = 0.20, CI 0.03 to 0.36) with a fragile p-value. "
  "<b>ANOVA:</b> living situation explains 0.2% (thickness) and 0.8% (TRAILB) of the variance; cognitive group explains 3.0% of the thickness variance (small, although highly significant) and 24.2% of the log10 TRAILB variance (large; this is expected because both are measures of cognitive status).")

H("10. Answer to the question, limitations and link to Phase 4")
P("<b>Answer.</b> In this sample, participants living alone and those living with a spouse/partner do not differ detectably in executive function (geometric-mean TRAILB ratio 1.02, 95% CI 0.94 to 1.10) or in frontal cortical thickness (difference 0.008 mm, 95% CI -0.010 to 0.027 mm); the four-group ANOVAs agree, and the effect sizes are negligible. This is <i>absence of evidence</i> of a difference, bounded by the confidence intervals, not proof that living situation is irrelevant, and the small groups (relative/friend, group) cannot be judged. "
  "The clear findings concern cognitive status: impaired participants have thinner frontal cortex (small effect) and much longer TRAILB times (large effect), and a thin frontal cortex goes with a weakly longer TRAILB (Spearman -0.10).")
P("<b>Limitations.</b> The sample consists of volunteers with MRI, so the p-values and intervals describe sampling variability under the assumption of random sampling and not selection effects. All analyses are unadjusted: living situation is entangled with sex (78% of those living alone are women), age and cognitive status (2.6% dementia among those living alone against 12.5% among those with a spouse/partner), which is why Phase 4 adjusts for age, sex and education. "
  "TRAILB is unavailable for 7% of sample A (more often in dementia), is capped at 300 s and is analysed on a log scale; thickness has a few implausibly thin values. Several tests were performed; the Holm adjustment is shown, and results outside the primary contrast are labelled secondary. The visit represented by each record and the imputation procedure remain unknown. Association is not causation.")
P("<b>Link to Phase 4.</b> The primary contrast will be re-examined with linear regression adjusted for age, sex and education (TRAILB on the log scale; thickness as a second response), including diagnostic checks and influence of the implausible thickness values, and the three models only-UDS, only-MRI and combined will be compared.")

H("11. Reproducibility")
P("All numbers, tables and figures come from <font face='Courier'>src/run_phase3.py</font> (the same code as <font face='Courier'>notebooks/phase3_analysis.ipynb</font>) applied to the two CSV files in <font face='Courier'>data/</font>; this report is built from <font face='Courier'>reports/phase3/tables/</font> and <font face='Courier'>figures/</font> by <font face='Courier'>src/build_report_phase3.py</font>. "
  "Simulation (5,000 samples) and bootstrap (10,000 resamples) use the fixed seed 1405. Software: Python with pandas, NumPy, SciPy and matplotlib.")

pre = r"""\documentclass[10pt,a4paper]{article}
\usepackage[a4paper,margin=2cm]{geometry}
\IfFileExists{cmap.sty}{\usepackage{cmap}}{}
\IfFileExists{lmodern.sty}{\usepackage[T1]{fontenc}\usepackage{lmodern}}{}
\usepackage{graphicx}
\usepackage{float}
\usepackage{array}
\usepackage[table]{xcolor}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\definecolor{hdr}{HTML}{DDE6F2}
\definecolor{navy}{HTML}{1F3A5F}
\usepackage{titlesec}
\titleformat{\section}{\large\bfseries\color{navy}}{}{0pt}{}
\titlespacing*{\section}{0pt}{12pt}{6pt}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt}
\sloppy
\pagestyle{fancy}\fancyhf{}
\fancyfoot[L]{\footnotesize\color{gray}Phase 3 report -- NACC Track C}
\fancyfoot[R]{\footnotesize\color{gray}Page \thepage}
\renewcommand{\headrulewidth}{0pt}
\begin{document}
"""
dest = ROOT / "reports" / "phase3" / "phase3_report.tex"
dest.write_text(pre + "\n".join(out) + "\n\\end{document}\n", encoding="utf-8")
print("wrote", dest)
