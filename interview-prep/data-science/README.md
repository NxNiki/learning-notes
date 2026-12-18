# Data scientist interview prep

A guide for preparing for data scientist interviews, mainly product and analytics roles that also ask about machine learning. It lists the usual interview rounds, what each round tests, a checklist per topic, an eight-week study plan, ways to structure answers, practice questions and resources.

What the interview rounds look like, and the resources, are written from general knowledge (December 2026), not from any one company's process. Companies differ: read each company's own description of its loop, and ask the recruiter which rounds you will have.

## Contents

1. [Interview rounds](#1-interview-rounds)
2. [Eight-week study plan](#2-eight-week-study-plan)
3. [Checklists by topic](#3-checklists-by-topic)
4. [How to structure answers](#4-how-to-structure-answers)
5. [Practice questions](#5-practice-questions)
6. [Resources](#6-resources)
7. [Progress log](#7-progress-log)

## 1. Interview rounds

A typical loop has a recruiter call, one or two technical screens, sometimes a take-home assignment, and then a final round of four to six interviews. The rounds below are the kinds that appear most often; most loops use four to six of them.

**SQL and data manipulation.** Writing queries live, usually on a shared editor without running them. Tests joins, aggregation, window functions, and turning a business question into a query. Sometimes the same task in pandas.

**Probability and statistics.** Short questions answered on paper or out loud: conditional probability, expected values, distributions, confidence intervals, hypothesis tests. Tests whether you can reason from first principles, not recall formulas.

**Experimentation (A/B testing).** Designing an experiment for a product change, choosing metrics, sizing it, and reading the result, including what can go wrong. In product roles this is often the most important round.

**Product sense and metrics.** Open questions such as "How would you measure the success of feature X?" or "Daily active users fell 10% yesterday. What do you do?" Tests structure, judgement and knowing which numbers matter to the business.

**Machine learning.** Concepts (bias and variance, regularization, tree models, evaluation metrics) and an ML case: framing a business problem as a model, choosing features, metrics and how to deploy and monitor the model.

**Coding.** Python, usually easier than software engineering interviews: data manipulation with pandas or plain Python, and easy-to-medium algorithm problems.

**Take-home or case presentation.** A dataset and a question, a few days to work on it, then a presentation of the findings. Tests the whole workflow and how clearly you communicate.

**Behavioural.** Past projects and how you worked with others: conflicts, mistakes, influence without authority, a decision made with incomplete data.

## 2. Eight-week study plan

About 8–10 hours a week. Each week has one main topic and keeps SQL warm. Move a week earlier if an interview is booked.

| Week | Main topic | Also |
| --- | --- | --- |
| 1 | Probability | 5 SQL problems |
| 2 | Statistics: sampling, confidence intervals, hypothesis tests | 5 SQL problems |
| 3 | Experimentation, part 1: design and sizing | 5 SQL problems |
| 4 | Experimentation, part 2: pitfalls and reading results | Write 3 behavioural stories |
| 5 | Product sense and metrics | 5 SQL problems, 2 pandas exercises |
| 6 | Machine learning concepts | 3 Python coding problems |
| 7 | ML case and take-home practice (one full take-home in 6 hours) | Finish behavioural stories |
| 8 | Mock interviews: one per round type, timed, out loud | Review the weakest checklist items |

## 3. Checklists by topic

Tick an item only when you can explain it out loud, without notes, in two minutes, with an example.

### 3.1 SQL and data manipulation

Practice in this repo: [SQL course notes](../../programming/sql/), [SQL LeetCode solutions](../../programming/sql/leetcode/), and the SQL section of [algorithms/leetcode/topics.md](../../algorithms/leetcode/topics.md#sql).

- [ ] Joins: inner, left, full, self join, anti-join (`NOT EXISTS` vs. `NOT IN` and its `NULL` trap)
- [ ] Aggregation with `GROUP BY` and `HAVING`; conditional aggregation (`SUM(CASE WHEN ... END)`)
- [ ] Window functions: `ROW_NUMBER`, `RANK`, `DENSE_RANK`, `LAG`, `LEAD`, running totals, moving averages
- [ ] Deduplication: keep the latest row per key
- [ ] Dates: daily, weekly and monthly rollups; gaps and streaks (consecutive days)
- [ ] Funnels: share of users reaching each step, in order
- [ ] Retention by cohort: users grouped by first-active week, share active in each later week
- [ ] Ratios done right: the denominator, users vs. events, avoiding double counting after a join
- [ ] The same tasks in pandas: `groupby`, `merge`, `pivot_table`, `rank`, `shift`, `rolling`

### 3.2 Probability

- [ ] Counting: permutations, combinations, "at least one" via the complement
- [ ] Conditional probability and Bayes' rule (the classic medical-test question)
- [ ] Independence, and why "independent" and "mutually exclusive" differ
- [ ] Expected value and variance; linearity of expectation (even for dependent variables)
- [ ] Distributions and when each appears: Bernoulli, binomial, geometric, Poisson, uniform, normal, exponential
- [ ] Law of large numbers and the central limit theorem: what each says and does not say
- [ ] Estimating an answer by simulation in Python, to check a calculation

### 3.3 Statistics

- [ ] Population vs. sample; standard deviation vs. standard error
- [ ] Confidence intervals: how to build one, and the correct way to say what one means
- [ ] Hypothesis tests: null and alternative, p-value (what it is and what it is not), type I and type II errors, power
- [ ] Which test when: t-test, z-test for proportions, chi-squared, Mann-Whitney; paired vs. unpaired
- [ ] Multiple comparisons: why testing 20 metrics finds one "significant", and corrections (Bonferroni, false discovery rate)
- [ ] Bootstrap: confidence intervals without a formula
- [ ] Linear regression: coefficients, assumptions, R², what multicollinearity does
- [ ] Logistic regression: odds, log-odds, reading a coefficient
- [ ] Correlation vs. causation; confounders; Simpson's paradox with a worked example

### 3.4 Experimentation (A/B testing)

Study notes: [A/B testing basics](../../data-science/ab-testing/) (sample size, assigning users, sample ratio mismatch, users from earlier tests, A/A tests), with worked examples and resources.

- [ ] The parts of a design: hypothesis, unit of randomization (user, session, device), primary metric, guardrail metrics (must not get worse), duration
- [ ] Sample size from baseline rate, minimum detectable effect, significance level and power; why halving the effect needs four times the users
- [ ] Sample ratio mismatch: the split is not what was planned, so the result can't be trusted
- [ ] Peeking: stopping when the p-value first dips below 0.05 inflates false positives; fixed horizon vs. sequential tests
- [ ] Novelty and learning effects; why one week is often too short
- [ ] Network effects and interference (marketplaces, social features); cluster or switchback designs
- [ ] Variance reduction with pre-experiment data (CUPED)
- [ ] Reading results: statistically significant vs. practically important; mixed results across metrics; segment results and their multiple-comparison risk
- [ ] When not to A/B test, and what to use instead (before/after with a control, difference-in-differences, synthetic control)

### 3.5 Product sense and metrics

- [ ] Choosing a success metric for a feature: tied to the user's goal and the business goal, sensitive enough to move, hard to game
- [ ] North-star metric vs. driver metrics vs. guardrail metrics
- [ ] Diagnosing a metric drop (the steps are in [section 4.2](#42-a-metric-dropped))
- [ ] Trade-offs: a change that raises engagement and lowers revenue; how to decide
- [ ] Common product metrics and their exact definitions: DAU/MAU, retention (day 1, 7, 30), conversion, average revenue per user, churn
- [ ] Knowing the products of the company you interview with: use them, and write down three metrics you would track

### 3.6 Machine learning

- [ ] Bias–variance trade-off; overfitting and how to detect it
- [ ] Regularization: L1 vs. L2, and why L1 sets coefficients to zero
- [ ] Trees, random forests, gradient boosting: how each works and when to prefer each
- [ ] Evaluation: accuracy, precision, recall, F1, ROC AUC vs. PR AUC, log loss; RMSE vs. MAE
- [ ] Class imbalance: resampling, class weights, choosing the threshold for the business cost
- [ ] Cross-validation; time-based splits for time-ordered data
- [ ] Data leakage: features that would not exist at prediction time
- [ ] Feature engineering for tabular data: encoding categories, missing values, scaling
- [ ] Clustering (k-means) and dimension reduction (PCA): what they do and their limits
- [ ] An ML case end to end (the steps are in [section 4.3](#43-an-ml-case))

### 3.7 Coding in Python

Practice in this repo: [algorithms/leetcode/](../../algorithms/leetcode/), by topic in [topics.md](../../algorithms/leetcode/topics.md).

- [ ] Lists, dictionaries, sets, `collections.Counter`, sorting with a key
- [ ] Easy-to-medium problems on arrays, strings, hash tables, two pointers
- [ ] pandas and NumPy without looking up common calls
- [ ] Writing a small function from a description, with a test case, talking through it

### 3.8 Behavioural

- [ ] Five to six stories written down in STAR form (Situation, Task, Action, Result), each with a number in the result
- [ ] Stories that cover: a project with impact, a conflict, a mistake and what changed after it, influencing without authority, a decision with incomplete data, explaining a technical result to non-technical people
- [ ] "Why data science, why this company, why now", answered in under a minute

## 4. How to structure answers

### 4.1 Designing an A/B test

1. Restate the change and the goal in one sentence.
2. Hypothesis: what should change for users, and which metric shows it.
3. Metrics: one primary metric, two or three guardrail metrics.
4. Unit of randomization, and whether users can affect each other.
5. Size: baseline rate, minimum effect worth detecting, significance level, power → users per group → duration (at least one or two full weeks).
6. Checks before reading results: sample ratio, data quality, no peeking.
7. Decision rule, agreed before the test starts: what result leads to launching, and what does not.

### 4.2 A metric dropped

1. Clarify the metric's definition and how much it fell, over what period, compared with what.
2. Check the data first: a logging change, a pipeline delay, a definition change.
3. External causes: season, holiday, a competitor, an outage, a marketing campaign ending.
4. Internal causes: a release, an experiment, a pricing change.
5. Segment the drop: platform, country, app version, new vs. returning users. Find where the drop is concentrated.
6. Break the metric into parts (for example, revenue = users × conversion × order value) and find which part moved.
7. Conclude with the most likely cause, how to confirm it, and what to do.

### 4.3 An ML case

1. The business goal, and how the model's output will be used (a ranking, a yes/no decision, a forecast).
2. The target: exactly what is predicted, and when it is known.
3. Data and features available at prediction time (no leakage).
4. A simple baseline first, then the model.
5. Offline metric, chosen for the business cost of each kind of error.
6. Online evaluation: an A/B test of the model against the current system.
7. Deployment and monitoring: data drift, retraining schedule, fallback when the model fails.

### 4.4 Any open question

Ask one or two clarifying questions, say your plan in two sentences before going into detail, think out loud, and end with a recommendation, not only analysis.

## 5. Practice questions

Write the answers in `answers/<topic>.md` next to this guide.

**SQL**
1. From `logins(user_id, login_date)`, find each user's longest streak of consecutive login days.
2. From `orders(order_id, user_id, created_at, amount)`, compute each user's second order date and the days between their first and second order.
3. Weekly retention: for users grouped by the week of their first login, the share who logged in again in each of the next four weeks.

**Probability**
1. A test for a condition that 1% of people have is 95% accurate both ways. A person tests positive. What is the chance they have the condition?
2. You roll a fair die until you get a six. What is the expected number of rolls?
3. Two people each arrive at a uniformly random time between 12:00 and 13:00 and wait 15 minutes. What is the chance they meet?

**Statistics and experiments**
1. A test shows +2% conversion with p = 0.03, but the treatment group has 52% of users instead of 50%. What do you do?
2. How many users per group do you need to detect a change in conversion from 10% to 10.5% with 80% power at 5% significance? Do it by formula, then check it with a simulation.
3. A new feature raises time spent but lowers purchases. Should it launch?

**Product**
1. How would you measure the success of a "save for later" button in a shopping app?
2. Weekly active users fell 8% last week. Walk through your investigation.

**Machine learning**
1. You are predicting which users will churn next month. Describe the target, the features, the metric and how the model will be used.
2. Your model has 99% accuracy on a fraud dataset. Why might it still be useless?

## 6. Resources

Picked from general knowledge; check for newer editions before buying.

| Resource | Covers | Use it for |
| --- | --- | --- |
| Nick Singh and Kevin Huo, *Ace the Data Science Interview* (2021) | All rounds, with many practice questions | The main question bank |
| Ron Kohavi, Diane Tang, Ya Xu, *Trustworthy Online Controlled Experiments* (2020) | A/B testing in depth, by people who ran experimentation at Microsoft, Google and LinkedIn | Experimentation weeks 3–4; more A/B testing resources are in [data-science/ab-testing](../../data-science/ab-testing/#9-resources) |
| Peter Bruce, Andrew Bruce, Peter Gedeck, *Practical Statistics for Data Scientists* (2nd ed., 2020) | The statistics a data scientist uses, with Python and R code | Statistics week 2 |
| Joseph Blitzstein and Jessica Hwang, *Introduction to Probability* (free online, with the Harvard Stat 110 lectures) | Probability from first principles | Probability week 1 |
| James, Witten, Hastie, Tibshirani, Taylor, *An Introduction to Statistical Learning with Applications in Python* (2023, free online) | Regression, classification, trees, resampling, unsupervised learning | ML week 6 |
| Chip Huyen, *Designing Machine Learning Systems* (2022) | Framing, data, deployment and monitoring of ML in production | ML case week 7 |
| DataLemur, StrataScratch, LeetCode SQL 50 | Interview-style SQL problems | SQL practice each week |

## 7. Progress log

One line per session: date, what was studied, what was hard.

| Date | Studied | Hard or missed |
| --- | --- | --- |
