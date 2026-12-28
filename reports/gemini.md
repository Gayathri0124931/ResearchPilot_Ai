# Benchmark: gemini-3.5-flash-lite

50 questions on 2026-12-28. Search used `sentence-transformers/all-MiniLM-L6-v2`, and the fact checker used `cross-encoder/nli-deberta-v3-small`.

| Metric | Result |
|---|---|
| Questions answered completely | 50.0% (22/44, 95% CI 36 to 64%) |
| Required facts found | 63.2% (55/87, 95% CI 53 to 73%) |
| Citation precision | 97.2% (106/109, 95% CI 92 to 99%) |
| Unanswerable questions left open | 100.0% (6/6, 95% CI 61 to 100%) |
| Conflicts between sources pointed out | 66.7% (4/6, 95% CI 30 to 90%) |
| Reported conflicts that are real | 87.5% (7/8, 95% CI 53 to 98%) |
| Research tasks completed | 67.1% (47/70, 95% CI 56 to 77%) |
| Publishers cited per report | 1.0 |
| Several publishers cited where the answer needs them | 64.3% (9/14, 95% CI 39 to 84%) |
| Claims rejected by the fact checker | 50 of 103 |
| Quotes rejected because the source does not contain them | 0 |
| Sentences replaced or removed by the final check | 7 |
| Seconds per report, mean / p50 / p95 | 19.5 / 16.6 / 38.9 |
| Model calls per report | 5.2 |
| Model cost per report | $0.00235 |

## Complete answers by type of question

| Type | Result |
|---|---|
| single | 62.5% (10/16, 95% CI 39 to 82%) |
| several | 38.5% (5/13, 95% CI 18 to 64%) |
| combine | 33.3% (3/9, 95% CI 12 to 65%) |
| conflict | 66.7% (4/6, 95% CI 30 to 90%) |
| unanswerable | 100.0% (6/6, 95% CI 61 to 100%) |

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
| Q06 | What is the most common use of AI in Taruvian factories? | missing: ai-inspection |
| Q08 | How much did Sundhara Motors pay for its AI inspection system? | missing: inspection-cost |
| Q10 | When does production start at Taruvia's first battery plant? | missing: battery-start |
| Q11 | Which company runs the only lithium battery recycling plant in Taruvia? | missing: reloop |
| Q13 | How long is the train journey from Port Calden to Lindow on the Northline? | missing: rail-68 |
| Q16 | How much retraining is guaranteed to workers affected by AI inspection at Sundhara Motors? | missing: union-80 |
| Q17 | Who built the Port Calden desalination plant, and how much did it cost? | missing: desal-builder, desal-cost |
| Q19 | Why was Terrane Resources fined, and how large was the fine? | missing: fine-used, fine-permit |
| Q20 | Which companies own the battery plant in Henna Valley, how much does it cost and how many people will it employ? | missing: battery-jobs |
| Q21 | Who founded Clarivue, how many employees does it have and how much money did it raise in 2024? | missing: clarivue-staff |
| Q26 | How many video consultations were held in 2024, and what share of the patients live in rural areas? | missing: tele-640 |
| Q27 | What caused the Ekrin Mobility recall, and which supplier was blamed? | missing: recall-supplier |
| Q28 | What did the study of diabetes patients find about video visits, and which patients used them less? | missing: tele-study, tele-75 |
| Q29 | What is the greatest barrier to AI in Taruvian factories, and how has the use of AI changed since 2022? | missing: ai-barrier |
| Q30 | Compare the 2024 market shares of Voltari, Ekrin Mobility and Sundhara Motors. | missing: ekrin-share |
| Q31 | How far did the final cost of the Northline exceed its original budget, and what caused the increase? | missing: rail-cause |
| Q34 | What are the benefits and the costs of the Port Calden desalination plant for the city's residents? | missing: desal-cost, bills-11 |
| Q35 | How successful is the Northline compared with expectations, in passengers, cost and schedule? | 2 wrong citations |
| Q36 | What is known about the environmental problems of lithium in Taruvia, from mining to recycling? | missing: fine, fine-used, recycle-9 |
| Q37 | How strongly did the electric scooter market grow from 2023 to 2024, and what role did the subsidy play? | missing: subsidy-old |
| Q38 | How is the national telehealth programme funded, how much is it used and does it work as well as visits in person? | missing: tele-cost, tele-study; 1 wrong citations |
| Q42 | By how much did telehealth cut the average waiting time for a doctor in Taruvia? | missing: tele-4, tele-9; conflict not pointed out |
| Q43 | What is planned for the Voltari factory in Dorsal, including the opening year and the number of jobs? | missing: dorsal-2026, dorsal-2027, dorsal-jobs; conflict not pointed out |
| Q44 | Describe the Kestrel lithium mine: its owner and its output in 2024. | reports a conflict that does not exist: "Terrane Resources stated that the Kestrel mine produced 14,000 tonnes of lithium in 2024." against "The environment agency fined Terrane Resources 2.5 million tarins in June 2024 because the Kestrel mine used too much water." |
