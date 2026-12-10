#!/usr/bin/env python3
"""Mutation gate for div_rem_unit: break the RTL on purpose, the testbench must notice.
Usage: python3 verif/mutate_div.py <project_root>
Each mutant is one text substitution in code/div_rem_unit.sv. A mutant is KILLED when the
testbench prints a failure (or the simulation errors). Survivors are re-run with other STEPS
values and with the exhaustive 8-bit run so you can see which test would catch them."""
import subprocess, sys, os, tempfile, shutil, concurrent.futures as cf

root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
rtl = open(f"{root}/code/div_rem_unit.sv").read()

M = [  # (name, old text, new text)
 ("compare > instead of >=",            "(rem_run >= {1'b0, aligned_q >> j})", "(rem_run > {1'b0, aligned_q >> j})"),
 ("stage ignores active",               "fits   = active && (rem_run", "fits   = (rem_run"),
 ("stage divisor shift off by one",     "(rem_run >= {1'b0, aligned_q >> j})", "(rem_run >= {1'b0, aligned_q >> (j+1)})"),
 ("active uses >=",                     "(left_q > CNT_W'(j))", "(left_q >= CNT_W'(j))"),
 ("quotient always shifts",             "if (active) quo_run", "if (1'b1)   quo_run"),
 ("stage adds instead of subtracts",   "rem_run = rem_run - {1'b0, aligned_q >> j};", "rem_run = rem_run + {1'b0, aligned_q >> j};"),
 ("counter steps by 1 not STEPS",      "RUN:     left_d = leave_run ? '0 : (left_q - CNT_W'(STEPS));", "RUN:     left_d = leave_run ? '0 : (left_q - CNT_W'(1));"),
 ("align shift +1",                     "assign align_shift = clz_b - clz_a;", "assign align_shift = clz_b - clz_a + 1'b1;"),
 ("one step too few",                   "assign steps_total = align_shift + 1'b1;", "assign steps_total = align_shift;"),
 ("a_lt_b uses <=",                     "assign a_lt_b = (mag_a < mag_b);", "assign a_lt_b = (mag_a <= mag_b);"),
 ("a_lt_b never true",                  "assign a_lt_b = (mag_a < mag_b);", "assign a_lt_b = 1'b0;"),
 ("quotient sign uses AND",             "(dividend_q[WIDTH-1] ^ divisor_q[WIDTH-1])", "(dividend_q[WIDTH-1] & divisor_q[WIDTH-1])"),
 ("remainder sign from divisor",        "assign neg_rem = signed_q && dividend_q[WIDTH-1];", "assign neg_rem = signed_q && divisor_q[WIDTH-1];"),
 ("overflow ignores signedness",        "assign signed_overflow = !funct3_i[`DIV_BIT_UNSIGNED] &&", "assign signed_overflow = 1'b1 &&"),
 ("overflow needs only dividend",       "(dividend_i == {1'b1, {(WIDTH - 1){1'b0}}}) &&\n                             (divisor_i == '1);", "(dividend_i == {1'b1, {(WIDTH - 1){1'b0}}});"),
 ("rem by zero returns 0",              "(divisor_zero ? dividend_i : '0) :", "(divisor_zero ? '0 : '0) :"),
 ("div by zero returns 0",              "(divisor_zero ? '1 : dividend_i);", "(divisor_zero ? '0 : dividend_i);"),
 ("overflow quotient wrong",            "(divisor_zero ? '1 : dividend_i);", "(divisor_zero ? '1 : '0);"),
 ("unsigned treated negative (divisor)","assign mag_b = (signed_q && divisor_q[WIDTH-1])", "assign mag_b = (divisor_q[WIDTH-1])"),
 ("negate off by one (dividend)",       "(~dividend_q + 1'b1) : dividend_q;", "(~dividend_q) : dividend_q;"),
 ("RUN exits one clock early",          "assign leave_run = (left_q <= CNT_W'(STEPS));", "assign leave_run = (left_q < CNT_W'(STEPS));"),
 ("ready high in DONE (double launch)", "assign ready_o  = (state_q == IDLE);", "assign ready_o  = (state_q == IDLE) || (state_q == DONE);"),
 ("done one state early",               "assign done_o   = (state_q == DONE);", "assign done_o   = (state_q == FINISH);"),
 ("quotient/remainder swapped",         "assign final_result = want_rem_q ?", "assign final_result = !want_rem_q ?"),
 ("divisor moves wrong distance",       "RUN:     aligned_d = aligned_q >> STEPS;", "RUN:     aligned_d = aligned_q >> 1;"),
 ("a<b remainder uses magnitude",       "result_d = want_rem_q ? dividend_q : '0;", "result_d = want_rem_q ? mag_a : '0;"),
 ("a<b quotient not zero",              "result_d = want_rem_q ? dividend_q : '0;", "result_d = want_rem_q ? dividend_q : dividend_q;"),
 ("accepts non-divide funct3",          "assign accept = ready_o && start_i && funct3_i[`DIV_BIT_IS_DIVOP];", "assign accept = ready_o && start_i;"),
 ("saved signedness inverted",          "{!funct3_i[`DIV_BIT_UNSIGNED], funct3_i[`DIV_BIT_WANT_REM]}", "{funct3_i[`DIV_BIT_UNSIGNED], funct3_i[`DIV_BIT_WANT_REM]}"),
 ("saved want_rem wrong bit",           "{!funct3_i[`DIV_BIT_UNSIGNED], funct3_i[`DIV_BIT_WANT_REM]}", "{!funct3_i[`DIV_BIT_UNSIGNED], funct3_i[`DIV_BIT_UNSIGNED]}"),
 ("reset does not return to idle",      "if (rst) state_q <= IDLE;", "if (1'b0) state_q <= IDLE;"),
 ("quotient not cleared in SETUP",      "SETUP:   quo_d = '0;", "SETUP:   quo_d = quo_q;"),
 ("remainder guard bit dropped",        "SETUP:   rem_d = {1'b0, mag_a};", "SETUP:   rem_d = {mag_a[WIDTH-1], mag_a};"),
 ("clz of zero wrong (dividend 0)",     "count_zeros = CNT_W'(WIDTH);                       // all-zero default", "count_zeros = '0;"),
]

def run(args):
    name, old, new = args
    if rtl.count(old) != 1:
        return name, "INVALID", f"pattern found {rtl.count(old)} times"
    d = tempfile.mkdtemp()
    os.makedirs(f"{d}/code"); os.makedirs(f"{d}/verif")
    for f in os.listdir(f"{root}/code"):
        shutil.copy(f"{root}/code/{f}", f"{d}/code/{f}")
    open(f"{d}/code/div_rem_unit.sv", "w").write(rtl.replace(old, new))
    def sim(params, tag):
        exe = f"{d}/{tag}"
        c = subprocess.run(["iverilog", "-g2012", "-I", f"{d}/code"] + params +
                           ["-o", exe, f"{root}/verif/div_rem_unit_tb.sv", f"{d}/code/div_rem_unit.sv"],
                           capture_output=True, text=True)
        if c.returncode: return "COMPILE-ERROR", c.stderr[:120]
        try:
            r = subprocess.run(["vvp", exe], capture_output=True, text=True, timeout=240)
        except subprocess.TimeoutExpired:
            return "KILLED", "timeout"
        out = r.stdout + r.stderr
        return ("SURVIVED", "") if "TB PASS" in out else ("KILLED", [l for l in out.splitlines() if "FAIL" in l or "rror" in l][:1])
    st, info = sim(["-P", "div_rem_unit_tb.STEPS=2"], "s2")
    extra = ""
    if st == "SURVIVED":
        for p, tag in ((["-P", "div_rem_unit_tb.STEPS=1"], "s1"), (["-P", "div_rem_unit_tb.STEPS=3"], "s3"),
                       (["-P", "div_rem_unit_tb.WIDTH=8", "-P", "div_rem_unit_tb.EXHAUSTIVE=1", "-P", "div_rem_unit_tb.STEPS=2"], "ex")):
            s2, _ = sim(p, tag)
            if s2 == "KILLED": extra = f"(killed only by {tag})"; break
    shutil.rmtree(d, ignore_errors=True)
    return name, st, extra or info

with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(run, M))
w = max(len(r[0]) for r in res)
for n, s, i in res: print(f"{n:{w}s}  {s:14s} {i}")
k = sum(1 for r in res if r[1] == "KILLED"); inv = sum(1 for r in res if r[1] in ("INVALID", "COMPILE-ERROR"))
print(f"\nmutants: {len(res)}  killed: {k}  survived: {sum(1 for r in res if r[1]=='SURVIVED')}  invalid/compile-error: {inv}")
