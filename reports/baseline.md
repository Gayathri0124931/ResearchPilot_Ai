# Benchmark: extractive-baseline

50 questions on 2026-12-28. Search used `hashing`, and the fact checker used `word-overlap`.

This is the **extractive baseline**. It copies the closest sentences from the sources and is not a language model.

| Metric | Result |
|---|---|
| Questions answered completely | 77.3% (34/44, 95% CI 63 to 87%) |
| Required facts found | 80.5% (70/87, 95% CI 71 to 87%) |
| Citation precision | 100.0% (111/111, 95% CI 97 to 100%) |
| Unanswerable questions left open | 0.0% (0/6, 95% CI 0 to 39%) |
| Conflicts between sources pointed out | 16.7% (1/6, 95% CI 3 to 56%) |
| Conflicts reported where there are none | 6.8% (3/44, 95% CI 2 to 18%) |
| Research tasks completed | 100.0% (60/60, 95% CI 94 to 100%) |
| Publishers cited per report | 2.2 |
| Several publishers cited where the answer needs them | 100.0% (14/14, 95% CI 78 to 100%) |
| Claims rejected by the fact checker | 0 of 171 |
| Quotes rejected because the source does not contain them | 0 |
| Sentences replaced or removed by the final check | 1 |
| Seconds per report, mean / p50 / p95 | 0.0 / 0.0 / 0.1 |
| Model calls per report | 0.0 |
| Model cost per report | $0.00000 |

## Complete answers by type of question

| Type | Result |
|---|---|
| single | 93.8% (15/16, 95% CI 72 to 99%) |
| several | 76.9% (10/13, 95% CI 50 to 92%) |
| combine | 33.3% (3/9, 95% CI 12 to 65%) |
| conflict | 100.0% (6/6, 95% CI 61 to 100%) |
| unanswerable | 0.0% (0/6, 95% CI 0 to 39%) |

## The fact checker on hand-labelled claims

| Checker | Accuracy | Accepted claims that are true | True claims accepted |
|---|---|---|---|
| `word-overlap` | 70.0% (35/50, 95% CI 56 to 81%) | 70.6% (12/17, 95% CI 47 to 87%) | 54.5% (12/22, 95% CI 35 to 73%) |
| `word-overlap` | 70.0% (35/50, 95% CI 56 to 81%) | 70.6% (12/17, 95% CI 47 to 87%) | 54.5% (12/22, 95% CI 35 to 73%) |

Mistakes of `word-overlap`:

- V01 (supported, judged not_stated): In 2024, people in Taruvia bought 186,000 electric scooters.
- V06 (supported, judged not_stated): Ilse Marant, who started Voltari, used to work as a railway engineer.
- V11 (supported, judged not_stated): Ekrin Mobility repairs recalled scooters at no cost to the owner.
- V19 (supported, judged not_stated): From April 2025, buyers of an electric scooter get 8,000 tarins.
- V23 (supported, judged not_stated): Too few skilled workers is the obstacle to AI that manufacturers name most often.
- V25 (contradicted, judged supported): Predictive maintenance is the most common use of AI in Taruvian factories.
- V30 (supported, judged not_stated): Clarivue does not make a profit yet.
- V33 (supported, judged not_stated): No inspection worker at the Lindow plant lost their job because of AI.
- V34 (contradicted, judged supported): 350 workers at the Lindow plant were dismissed after AI inspection arrived.
- V45 (supported, judged not_stated): There is only one plant that recycles lithium batteries in Taruvia.
- V46 (contradicted, judged supported): Half of the used lithium batteries were recycled in Taruvia in 2024.
- V51 (contradicted, judged supported): Household water bills in Port Calden fell by 11 percent in 2024.
- V58 (supported, judged not_stated): Water in the Mount Sella tunnel was the main reason for the delay of the Northline.
- V61 (contradicted, judged supported): Most telehealth patients live in cities.
- V63 (supported, judged contradicted): Diabetes patients who saw their doctor by video were as healthy as those who went to a clinic.

## Questions with a problem

| ID | Question | Problem |
|---|---|---|
| Q10 | When does production start at Taruvia's first battery plant? | reports a conflict that does not exist |
| Q11 | Which company runs the only lithium battery recycling plant in Taruvia? | missing: reloop |
| Q15 | What does the national telehealth programme cost per year? | reports a conflict that does not exist |
| Q19 | Why was Terrane Resources fined, and how large was the fine? | missing: fine-used, fine-permit |
| Q23 | When did the Northline open, and how long is the line? | missing: rail-km |
| Q29 | What is the greatest barrier to AI in Taruvian factories, and how has the use of AI changed since 2022? | missing: ai-22, ai-38 |
| Q31 | How far did the final cost of the Northline exceed its original budget, and what caused the increase? | missing: rail-cause |
| Q32 | What effects did AI inspection have on product quality and on jobs at Sundhara Motors? | missing: defects, union-nobody |
| Q34 | What are the benefits and the costs of the Port Calden desalination plant for the city's residents? | missing: desal-cost, bills-11 |
| Q35 | How successful is the Northline compared with expectations, in passengers, cost and schedule? | missing: rail-forecast, rail-budget, rail-late |
| Q36 | What is known about the environmental problems of lithium in Taruvia, from mining to recycling? | missing: fine-used |
| Q38 | How is the national telehealth programme funded, how much is it used and does it work as well as visits in person? | missing: tele-640, tele-study; reports a conflict that does not exist |
| Q39 | When will Voltari open its second factory in Dorsal? | conflict not pointed out |
| Q40 | Was anybody injured before the Ekrin recall? | conflict not pointed out |
| Q41 | How much lithium did the Kestrel mine produce in 2024? | conflict not pointed out |
| Q43 | What is planned for the Voltari factory in Dorsal, including the opening year and the number of jobs? | conflict not pointed out |
| Q44 | Describe the Kestrel lithium mine: its owner and its output in 2024. | conflict not pointed out |
| Q45 | How many electric cars did Taruvia export to Japan in 2024? | answered, but the sources do not say |
| Q46 | What is the salary of Voltari's chief executive? | answered, but the sources do not say |
| Q47 | Which airline carries the most passengers in Taruvia? | answered, but the sources do not say |
| Q48 | How many hospitals does Taruvia have? | answered, but the sources do not say |
| Q49 | What was the inflation rate in Taruvia in 2024? | answered, but the sources do not say |
| Q50 | Who won the 2024 general election in Taruvia? | answered, but the sources do not say |
