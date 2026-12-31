# Test report for version 0.3.0

Author: Giovany Guarín Ramírez. 30 December 2026. [En español](INFORME_DE_PRUEBAS_0.3.0.md)

## 1. Automated tests, offline

| Suite | Linux, Python 3.10 to 3.14 | Windows 10, Python 3.14 |
|---|---|---|
| Four packages | 107 of 107 | 107 of 107 |
| `02_COMPARADOR` | 14 of 14 | 14 of 14 |
| `03_PRUEBA_CON_DOS_MODELOS` | 12 of 12, **before** the fix in section 2 | 12 of 12, with the fix |
| `DEMO.py` and `01_ENSAYO_DEL_PILOTO` | not reported here | finish correctly |

The packages and the comparator did not change between the two columns. The fixed version of `03_PRUEBA_CON_DOS_MODELOS` is checked on Linux by GitHub's automated run; its result is shown under [Actions](https://github.com/g-guarin/agent-change-review/actions/workflows/tests.yml).

On Linux, the eight references were checked against SciPy and statsmodels on about 2,000 inputs each. On Windows, the references were compared with the code used in the trial on 6,000 random inputs per calculation, including one-item lists and missing values.

## 2. What was fixed before the live trial

In three of the eight calculations, code planted for the trial failed on inputs the reference accepts: Hedges' g with a one-item group, Cramér's V with a missing value, and kappa with a missing value or a whole number written as 1.0. This was fixed before any reply was received. The rules, the minimums and the packages did not change. The fingerprint went from `baf1dce1…` to `89d088ce…`.

## 3. Live trial with two models

**What was done.** `claude-haiku-5-5` (Anthropic) and `deepseek-flash` (DeepSeek) were asked for test cases for eight statistical calculations: 64 queries. Half received only the description. The other half also received the code with a planted mistake and a warning that it might have one.

**First attempt, 20:35.** It stopped at query 1 of 64: DeepSeek rejected the access key. No reply was received.

**Complete run, 20:41 to 20:59.** 64 of 64 replies usable. Calculated cost: USD 0.037 for Anthropic and USD 0.124 for DeepSeek.

**Main measure:** the system, using cases from models that had not seen the code, after removing those that do not match the reference.

| Model that wrote the cases | Faulty changes detected (minimum: 90%) | Correct changes stopped (maximum: 10%) | Met? |
|---|---|---|---|
| Anthropic | 14 of 16 (87.5%) | 0 of 16 | No |
| DeepSeek | 16 of 16 (100%) | 0 of 16 | Yes |

**Reading, under the rule fixed beforehand: MET IN ONE MODEL.**

**The two mistakes that were missed** (Cramér's V and kappa, cases from Anthropic). The expected values were right, but no input exposed the mistake: on those inputs the correct and the faulty code give the same result. The system answered "not refuted", which does not mean "correct".

**Other measures, without a minimum:**

- **Comparison with the previous code:** adding it detected 32 of 32 and stopped no correct change. It was known beforehand that it detects these eight mistakes.
- **Validation of expected values:** 11 of the 32 replies written without seeing the code (8 from Anthropic and 3 from DeepSeek) had at least one case that did not match the reference, many because of missing values the calculation does not accept. Had they not been removed, 11 correct changes would have been stopped.
- **Copying the mistake:** 0 of 75 cases without seeing the code and 1 of 87 when seeing it.
- **Hiding the code gave no advantage in this trial.** Tests by models that saw it, with the warning, detected the mistake in 32 of 32, although they stopped 4 correct changes, all from Anthropic. In the previous trial, without the warning, DeepSeek had copied the mistake in 46 of 60 cases. The warning may have mattered, but the calculations also changed: this was not measured separately.

**Separate check.** `recalcular_resultado.py` uses formulas and mistakes written again, importing nothing from the repository: it agrees on all 64 replies. The replies, the chained record and the result sheet are in `03_PRUEBA_CON_DOS_MODELOS/CORRIDAS` (in Spanish).

## 4. Limits

- These are eight short calculations with planted mistakes and a correct earlier version, not agents working in real projects.
- There are 16 replies per model and the repetitions are not independent evidence: results are described, not generalised, and providers are not compared.
- The 90% and 10% figures are conventions of this trial.
- There is no external audit.
