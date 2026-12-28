# Benchmark: extractive-baseline

50 questions on 2026-12-28. Search used `sentence-transformers/all-MiniLM-L6-v2`, and the fact checker used `cross-encoder/nli-deberta-v3-small`.

This is the **extractive baseline**. It copies the closest sentences from the sources and is not a language model.

| Metric | Result |
|---|---|
| Questions answered completely | 56.8% (25/44, 95% CI 42 to 70%) |
| Required facts found | 70.1% (61/87, 95% CI 60 to 79%) |
| Citation precision | 99.0% (97/98, 95% CI 94 to 100%) |
| Unanswerable questions left open | 16.7% (1/6, 95% CI 3 to 56%) |
| Conflicts between sources pointed out | 66.7% (4/6, 95% CI 30 to 90%) |
| Reported conflicts that are real | 60.0% (9/15, 95% CI 36 to 80%) |
| Research tasks completed | 90.0% (54/60, 95% CI 80 to 95%) |
| Publishers cited per report | 2.4 |
| Several publishers cited where the answer needs them | 92.9% (13/14, 95% CI 69 to 99%) |
| Claims rejected by the fact checker | 0 of 150 |
| Quotes rejected because the source does not contain them | 0 |
| Sentences replaced or removed by the final check | 0 |
| Seconds per report, mean / p50 / p95 | 1.9 / 2.0 / 2.5 |
| Model calls per report | 0.0 |
| Model cost per report | $0.00000 |

## Complete answers by type of question

| Type | Result |
|---|---|
| single | 62.5% (10/16, 95% CI 39 to 82%) |
| several | 53.8% (7/13, 95% CI 29 to 77%) |
| combine | 33.3% (3/9, 95% CI 12 to 65%) |
| conflict | 83.3% (5/6, 95% CI 44 to 97%) |
| unanswerable | 16.7% (1/6, 95% CI 3 to 56%) |

## The fact checker on hand-labelled claims

| Checker | Accuracy | Accepted claims that are true | True claims accepted |
|---|---|---|---|
| `cross-encoder/nli-deberta-v3-small` | 92.0% (46/50, 95% CI 81 to 97%) | 100.0% (18/18, 95% CI 82 to 100%) | 81.8% (18/22, 95% CI 61 to 93%) |
| `word-overlap` | 70.0% (35/50, 95% CI 56 to 81%) | 70.6% (12/17, 95% CI 47 to 87%) | 54.5% (12/22, 95% CI 35 to 73%) |

Mistakes of `cross-encoder/nli-deberta-v3-small`:

- V11 (supported, judged not_stated): Ekrin Mobility repairs recalled scooters at no cost to the owner.
- V45 (supported, judged not_stated): There is only one plant that recycles lithium batteries in Taruvia.
- V53 (supported, judged not_stated): The trip between Port Calden and Lindow on the Northline takes 68 minutes.
- V58 (supported, judged not_stated): Water in the Mount Sella tunnel was the main reason for the delay of the Northline.

## Questions with a problem

| ID | Question | Problem |
|---|---|---|
| Q07 | Who led Clarivue's funding round in May 2024? | reports a conflict that does not exist: "The inspection system was built by the start-up Clarivue and cost 4.2 million tarins." against "Clarivue raised 18 million tarins in May 2024 in a funding round led by Harbour Fund. The start-up wants to use the money to enter two neighbouring countries." |
| Q08 | How much did Sundhara Motors pay for its AI inspection system? | missing: inspection-cost |
| Q09 | How many years is the Kestrel lithium mine expected to operate? | missing: mine-life; reports a conflict that does not exist: "The Kestrel mine produced 14,000 tonnes of lithium in 2024, its owner Terrane Resources said." against "The environment agency fined Terrane Resources 2.5 million tarins in June 2024 because the Kestrel mine used too much water. The mine used 3.1 million cubic metres in 2023, while its permit allows 2.4 million cubic metres a year." |
| Q10 | When does production start at Taruvia's first battery plant? | missing: battery-start |
| Q11 | Which company runs the only lithium battery recycling plant in Taruvia? | missing: reloop |
| Q13 | How long is the train journey from Port Calden to Lindow on the Northline? | missing: rail-68 |
| Q16 | How much retraining is guaranteed to workers affected by AI inspection at Sundhara Motors? | missing: union-80 |
| Q17 | Who built the Port Calden desalination plant, and how much did it cost? | missing: desal-builder, desal-cost |
| Q18 | What will happen to the electric scooter subsidy in April 2025, and how many buyers had received it by the end of 2024? | missing: subsidy-buyers |
| Q19 | Why was Terrane Resources fined, and how large was the fine? | missing: fine-used, fine-permit |
| Q21 | Who founded Clarivue, how many employees does it have and how much money did it raise in 2024? | reports a conflict that does not exist: "The inspection system was built by the start-up Clarivue and cost 4.2 million tarins." against "Clarivue raised 18 million tarins in May 2024 in a funding round led by Harbour Fund. The start-up wants to use the money to enter two neighbouring countries." |
| Q23 | When did the Northline open, and how long is the line? | missing: rail-km |
| Q25 | What share of lithium batteries is recycled in Taruvia, and what is the government's target? | missing: recycle-50 |
| Q28 | What did the study of diabetes patients find about video visits, and which patients used them less? | missing: tele-study |
| Q31 | How far did the final cost of the Northline exceed its original budget, and what caused the increase? | missing: rail-cause |
| Q32 | What effects did AI inspection have on product quality and on jobs at Sundhara Motors? | missing: defects, union-nobody |
| Q34 | What are the benefits and the costs of the Port Calden desalination plant for the city's residents? | missing: desal-cost, bills-11 |
| Q35 | How successful is the Northline compared with expectations, in passengers, cost and schedule? | missing: rail-forecast, rail-budget |
| Q36 | What is known about the environmental problems of lithium in Taruvia, from mining to recycling? | missing: fine, fine-used |
| Q38 | How is the national telehealth programme funded, how much is it used and does it work as well as visits in person? | missing: tele-640, tele-study |
| Q41 | How much lithium did the Kestrel mine produce in 2024? | 1 wrong citations; conflict not pointed out; reports a conflict that does not exist: "The Kestrel mine produced 14,000 tonnes of lithium in 2024, its owner Terrane Resources said." against "The environment agency fined Terrane Resources 2.5 million tarins in June 2024 because the Kestrel mine used too much water. The mine used 3.1 million cubic metres in 2023, while its permit allows 2.4 million cubic metres a year." |
| Q43 | What is planned for the Voltari factory in Dorsal, including the opening year and the number of jobs? | missing: dorsal-jobs |
| Q44 | Describe the Kestrel lithium mine: its owner and its output in 2024. | conflict not pointed out; reports a conflict that does not exist: "The Kestrel mine produced 14,000 tonnes of lithium in 2024, its owner Terrane Resources said." against "The environment agency fined Terrane Resources 2.5 million tarins in June 2024 because the Kestrel mine used too much water. The mine used 3.1 million cubic metres in 2023, while its permit allows 2.4 million cubic metres a year." |
| Q45 | How many electric cars did Taruvia export to Japan in 2024? | answered, but the sources do not say |
| Q46 | What is the salary of Voltari's chief executive? | answered, but the sources do not say; reports a conflict that does not exist: "The council sold the land to Voltari for 7 million tarins." against "Taruvia's first battery plant is being built in Henna Valley by Volta-Cell, a joint venture of Voltari and Terrane Resources. The battery plant costs 640 million tarins." |
| Q47 | Which airline carries the most passengers in Taruvia? | answered, but the sources do not say |
| Q48 | How many hospitals does Taruvia have? | answered, but the sources do not say |
| Q49 | What was the inflation rate in Taruvia in 2024? | answered, but the sources do not say |
