# A/B testing: the basics

How to design, run and check an online A/B test (also called a randomized controlled experiment): how many users you need, how users are put into groups, how to check the groups came out as designed, what to do about users who were in earlier tests, and when to run an A/A test. Every number in the worked examples was computed in Python with `statistics.NormalDist` on 2026-12-18.

## Contents

1. [The idea and the words](#1-the-idea-and-the-words)
2. [Sample size](#2-sample-size)
3. [Putting users into groups](#3-putting-users-into-groups)
4. [Checking the groups: sample ratio mismatch](#4-checking-the-groups-sample-ratio-mismatch)
5. [Users from earlier tests](#5-users-from-earlier-tests)
6. [A/A tests](#6-aa-tests)
7. [Reading the result](#7-reading-the-result)
8. [Checklist for one test](#8-checklist-for-one-test)
9. [Resources](#9-resources)

## 1. The idea and the words

Users are split at random into a **control** group (the current product) and a **treatment** group (the change). Because the split is random, the only systematic difference between the groups is the change, so a difference in their metrics that is too large to be chance is caused by the change.

| Term | Plain meaning |
| --- | --- |
| Variant | One version being tested: control, or a treatment |
| Unit of randomization | What is assigned to a group: usually a user, sometimes a session, device, page view or city |
| Primary metric | The one metric the decision is based on, for example conversion rate |
| Guardrail metric | A metric that must not get worse, for example page load time or crash rate |
| Significance level (α) | The false-positive rate you accept: the chance of calling a change "significant" when it does nothing. Usually 5% |
| Power (1 − β) | The chance of detecting an effect if it is really there at the size you planned for. Usually 80% |
| Minimum detectable effect (MDE) | The smallest effect the test is sized to detect. Smaller effects may exist but will usually be missed |
| Sample ratio mismatch (SRM) | The groups' sizes differ from the planned split by more than chance allows |

**Abbreviations used in these notes**

| Abbreviation | Full name | Meaning |
| --- | --- | --- |
| A/B test | Test of version A against version B | Control (A) against treatment (B); A/B/n has more than one treatment |
| A/A test | Test of version A against itself | Both groups get the same product; checks the testing system ([section 6](#6-aa-tests)) |
| MDE | Minimum detectable effect | The smallest effect a test is sized to detect ([section 2](#2-sample-size)) |
| SRM | Sample ratio mismatch | Group sizes differ from the planned split by more than chance ([section 4](#4-checking-the-groups-sample-ratio-mismatch)) |
| CUPED | Controlled-experiment Using Pre-Experiment Data | Reduces variance by adjusting each user's metric with the same metric from before the test (Deng et al., 2013) |
| CI | Confidence interval | The range of effects consistent with the data, at a stated confidence level such as 95% |
| QA | Quality assurance | Testers who check a feature before or during a release |
| MD5 | Message-Digest algorithm 5 | A standard hash function; used here only to spread users evenly, not for security |
| UTF-8 | Unicode Transformation Format, 8-bit | The standard way to turn text into bytes |
| ExP, XP | Experimentation Platform | Microsoft's (ExP), Netflix's and Uber's (XP) internal experimentation systems |
| ERF | Experiment Reporting Framework | Airbnb's experiment analysis system |
| T-REX | Targeting, Ramping and Experimentation | LinkedIn's experimentation platform (XLNT is an older LinkedIn platform name; the sources seen give no expansion) |
| KDD | ACM SIGKDD Conference on Knowledge Discovery and Data Mining | Conference where many experimentation papers appear |
| WSDM | ACM International Conference on Web Search and Data Mining | Conference |
| ICSE | International Conference on Software Engineering | Conference |
| ICSA | IEEE International Conference on Software Architecture | Conference |

## 2. Sample size

### 2.1 What it depends on

The number of users per group depends on four things:

- **Baseline rate or variance of the metric.** Noisier metrics need more users.
- **Minimum detectable effect.** The users needed grow with 1 / effect². Halving the effect you want to detect needs four times the users.
- **Significance level.** A stricter α (for example 1%) needs more users.
- **Power.** Higher power (for example 90%) needs more users.

### 2.2 The formula for a conversion rate

For a baseline rate p₁ and a target rate p₂, with p̄ the average of the two, each group needs:

```math
n = \frac{\left(z_{1-\alpha/2}\sqrt{2\,\bar p(1-\bar p)} + z_{1-\beta}\sqrt{p_1(1-p_1) + p_2(1-p_2)}\right)^2}{(p_2 - p_1)^2}
```

With α = 5% (two-sided) and 80% power, z₁₋α/₂ = 1.96 and z₁₋β = 0.84.

A quick approximation for the same α and power is **n ≈ 16 σ² / δ²** per group, where σ² is the metric's variance (p(1 − p) for a rate) and δ is the absolute effect.

### 2.3 Worked example

Conversion is 10% today. You want to detect a rise to 10.5% (an absolute effect of 0.5 percentage points, or 5% relative).

| Setting | Users per group |
| --- | --- |
| 10% → 10.5%, α = 5%, power 80% (formula) | 57,763 |
| Same, quick approximation 16 × 0.1 × 0.9 / 0.005² | 57,600 |
| 10% → 10.5%, power 90% | 77,328 |
| 10% → 11% (effect doubled) | 14,751 (about a quarter) |
| 10% → 10.25% (effect halved) | 228,555 (about four times) |

### 2.4 From users to duration

Duration = (users per group × number of groups) / eligible users per day. For the first row, with 20,000 eligible users a day: 57,763 × 2 / 20,000 ≈ 5.8 days.

Round up to **whole weeks**, at least one and usually two. Users behave differently on weekdays and weekends, so a test that stops mid-week compares an uneven mix of days. Decide the duration before the test starts and do not stop early when the result looks good (see [section 7](#7-reading-the-result)).

If the duration comes out far too long, the options are: accept a larger minimum detectable effect (MDE), choose a more sensitive metric (for example "added to cart" instead of "purchased"), reduce variance with pre-experiment data (CUPED, Controlled-experiment Using Pre-Experiment Data; see the resources), or send more traffic to the test.

### 2.5 Analysis unit vs. randomization unit

The formula assumes each user is one independent observation. If you randomize users but compute a metric per page view (for example click-through rate = clicks / page views), page views from the same user are correlated, and the simple formula underestimates the variance. You then get too many "significant" results. Use the delta method or a bootstrap over users for such ratio metrics. An A/A test ([section 6](#6-aa-tests)) shows whether your variance estimate is right.

## 3. Putting users into groups

### 3.1 What a good assignment does

- **Random:** nothing about the user decides the group, so the groups are alike in everything except the change.
- **Stable:** a user gets the same group every time they come back, on every server. Otherwise one person sees both versions and the comparison is blurred.
- **Independent between experiments:** being in treatment for test A says nothing about the group in test B.

### 3.2 Deterministic hashing

Most systems don't store a random draw per user. They compute the group from a hash:

```
bucket = hash(experiment_id + ":" + user_id) mod 1000
bucket 0–499   -> control
bucket 500–999 -> treatment
```

- The same user and experiment always give the same bucket, so assignment is stable without a lookup table.
- Including `experiment_id` in the hashed text (the *salt*) gives every experiment a fresh, independent split. Hashing only `user_id` would put the same users in treatment for every experiment, which causes the carry-over problems of [section 5](#5-users-from-earlier-tests).
- 1,000 buckets allow uneven splits and gradual ramp-up: 1% → 5% → 50% of users, by giving treatment more buckets over time. Analyse only the period at the final split, or each period separately.
- Use a well-mixed hash (for example MD5, the Message-Digest algorithm 5, or MurmurHash), not a language's built-in `hash()`, which may differ between processes or versions.

### 3.3 Choosing the unit

| Unit | Use when | Watch out for |
| --- | --- | --- |
| User (logged-in ID) | Most product changes | Logged-out users need a cookie or device ID instead |
| Device or cookie | Users are not logged in | One person on two devices can see both versions |
| Session or page view | Invisible changes, such as ranking tweaks, and you need many units | A user can notice changes between visits; metrics per user become harder |
| Cluster (city, market, time slot) | Users affect each other: marketplaces, social features, shared inventory | Far fewer units, so far less power |

### 3.4 Triggering: who goes into the analysis

Triggering decides **which assigned users go into the analysis**. It does not create a third group: every user is still assigned to control or treatment as usual. A user is *triggered* when they reach the point where control and treatment differ, for example the checkout page when the checkout page changed. Analysing only triggered users removes users who never saw the change: they add noise but no signal.

Analysing all assigned users is not wrong. The result is unbiased, but noisier, so the test needs more users or more time.

**Example.** The checkout page changes. Each group has 100,000 users who open the app; 5,000 per group (5%) reach checkout. In control, 40% of checkout visitors buy (2,000 purchases); in treatment, 44% buy (2,200 purchases).

| Analysis | Control | Treatment | Users per group needed to detect the difference (α = 5%, power 80%) |
| --- | --- | --- | --- |
| All assigned users | 2,000 / 100,000 = 2.0% | 2,200 / 100,000 = 2.2% | 80,682 app users |
| Triggered users only | 2,000 / 5,000 = 40% | 2,200 / 5,000 = 44% | 2,389 checkout visitors, about 47,780 app users at a 5% visit rate |

Both analyses count the same 200 extra purchases. In the all-users analysis, the 95,000 users per group who never reached checkout shrink the effect from +4 points to +0.2 points, and the test needs about 1.7 times as many users. (Computed with the formula of [section 2.2](#22-the-formula-for-a-conversion-rate) on 2026-12-18.) The gain is larger when untriggered users still vary a lot on the metric, for example revenue from all parts of the app.

**The trigger condition must be the same in both groups.** Log "user reached the checkout page" for control users too: they saw the old page, but they reached the place where the change would have appeared. Two common mistakes:

- **Triggering only where the new element appears**, for example "new banner shown". Control has no banner and so no trigger events, and the analysis ends up comparing triggered treatment users with all control users.
- **A trigger the change can affect**, for example "clicked the new button", or "reached checkout" when the change is on the page *before* checkout. The change then decides who is counted: if the new design sends more casual users to checkout, the treatment's triggered users differ from control's for that reason alone. The trigger must happen before the change can influence the user.

**In practice:** assignment is unchanged (every user gets a group from the rule in [section 3.7](#37-the-assignment-rule-as-an-agreement-between-teams)). The trigger is the exposure event, logged for both groups with the user's group, and the analysis filters on that event.

**Report two numbers:**

- **Triggered effect** (+4 points among checkout visitors): whether the change works.
- **Diluted effect** (triggered effect × share of users triggered: +4 points × 5% = +0.2 points): the impact on the whole product, for a business case.

### 3.5 Splitting by the last digits of the user ID vs. hashing

A common shortcut is to split by the last two digits of the user ID, for example `00`–`49` → control and `50`–`99` → treatment. It gives a stable split, but it has three problems:

- **The same users are grouped together in every test.** Every test inherits the leftover effects of all earlier tests ([section 5](#5-users-from-earlier-tests)). A hand-made rule that mixes the old groups into the new ones balances only the one earlier test it was designed for, and becomes hard to get right and to check after several tests.
- **The digits are only as random as the way IDs are created.** Some databases step IDs by 2 or more, so some last digits never occur. Some ID schemes put a shard number, region or check digit at the end. Test and staff accounts are often created in batches of consecutive IDs.
- **Tests running at the same time** need even more hand-made rules to keep their groups independent.

Hashing the user ID with a new salt per test ([section 3.2](#32-deterministic-hashing)) solves all three problems: every test gets a fresh split that is spread evenly over all earlier tests' groups, and patterns in the IDs don't matter. Switching to hashing can happen at the next test, with no waiting period.

Whichever method is used, two checks are cheap:

1. **Are the buckets even?** Count users per bucket (or per last-two-digit value). Each of the 100 values should hold about 1% of users.
2. **Are earlier tests' groups balanced?** Cross-tabulate the new groups against the old ones. Each new group should hold the same share of old-treatment users (a chi-squared test, as in [section 4](#4-checking-the-groups-sample-ratio-mismatch)).

### 3.6 Where the assignment lives

The group must be known when the user makes a request, so the **backend service** assigns it. Neither database decides:

| Piece | Where | What it holds or does |
| --- | --- | --- |
| Experiment settings | Transactional database (such as MySQL) or a config or feature-flag service | One row per test: experiment name, split, start and end time, who is eligible |
| Assignment | Backend, in one shared function used by every service | Computes the group from the experiment name and user ID on each request; no per-user table, no database lookup |
| Exposure log | Event pipeline → analytics database (such as Redshift) | One event when a user actually sees the tested feature: user ID, experiment name, group, time, app version |
| Analysis and checks | Analytics database | Metrics by group, group-size checks, balance against earlier tests, and recomputing each logged group to catch bugs |

- **Not in the transactional database:** a per-user assignment table, or computing the group in a query, adds a read to every request and creates a second copy of the rule that can drift from the backend's. The exception: if assignments must never change even when the split changes mid-test, store each user's first assignment and look it up afterwards.
- **Not in the analytics database:** its data arrives after the fact, often hours later, so it can't decide what a user sees now. Its job is to check.

### 3.7 The assignment rule as an agreement between teams

The data team owns the experiment settings and the analysis. The backend team owns the code. Both must compute exactly the same group, so the rule is written down as an agreement:

1. **Input text:** `experiment_name + ":" + user_id`, with `user_id` as a plain base-10 integer (no leading zeros, no `.0`). Experiment names use ASCII characters only.
2. **Bucket:** MD5 of the input text encoded as UTF-8, as hex; the first 8 hex characters read as a base-16 number; the remainder mod 100. (100 buckets give 1% steps, the same as splitting by two digits; [section 3.2](#32-deterministic-hashing) uses 1,000 for finer steps.)
3. **Group:** the experiment settings map bucket ranges to group names, for example 0–49 → `control` and 50–99 → `treatment`. Logs carry the group name.
4. **Names are never reused.** A new test, or a restart after a bug, gets a new name, which gives a fresh split. Changing the name during a test reassigns every user.
5. **Exposure event:** user ID, experiment name, group, timestamp and app version, logged when the user reaches the changed feature.

**Reference function and test examples.** Every implementation (each backend service, mobile apps if they assign groups themselves, the analytics SQL) must reproduce the test examples below. The examples were computed with this Python function on 2026-12-18; the SQL version was not run.

```python
import hashlib

def bucket(experiment_name: str, user_id: int) -> int:
    text = f"{experiment_name}:{user_id}"
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16) % 100
```

| Experiment name | `user_id` | First 8 hex characters of MD5 | Bucket | Group with a 50/50 split |
| --- | --- | --- | --- | --- |
| `checkout_test_2026_12` | 1 | `083314d8` | 0 | control |
| `checkout_test_2026_12` | 12345 | `024543b5` | 49 | control |
| `checkout_test_2026_12` | 9876543210 | `83b73767` | 67 | treatment |

Over user IDs 0 to 199,999 this function put between 1,872 and 2,103 users in each bucket (2,000 expected), so sequential IDs spread evenly.

The same rule in Redshift SQL (not run; check it against the test examples first):

```sql
MOD(STRTOL(LEFT(MD5('checkout_test_2026_12:' || user_id::varchar), 8), 16), 100) AS bucket
```

**Where implementations go wrong.** MD5 is a fixed standard, so the same input bytes give the same hash everywhere. Mismatches come from the steps around it:

- Different input text: `12345` written as `12345.0` or `0012345`, spaces or capital letters in the experiment name, another separator.
- Turning hex into a number: in Java, `Integer.parseInt("83b73767", 16)` throws an error because the value is above the largest signed 32-bit integer; use `Long.parseLong` or `Integer.parseUnsignedInt`. A signed overflow elsewhere gives negative numbers and wrong buckets.
- An old app version or service running an old copy of the function.

**Other details to agree on:**

- **Forced groups for quality assurance (QA) testers:** log overrides with a flag and exclude them from the analysis.
- **Ramp-up:** only widen the treatment's bucket range (for example 0–9, then 0–49), never move users between groups, and record each change with its time.

### 3.8 Log the served group; recompute only to check

Recomputing the bucket in the analytics database shows which group a user *should* have been in, not which group they were *served*. Caching, fallback code paths and old app versions can serve something else. So:

- The backend logs the group with every exposure event, and the analysis uses the **logged group** as the record.
- A daily check recomputes the bucket for each logged exposure and compares it with the logged group. Any mismatch is a bug to fix before reading results.

A dedicated assignment service (one network call per request) gives one place for the rule, forced groups, ramp-up and mutually exclusive tests. But it adds latency and a dependency: if it is down and the backend falls back to control, group sizes no longer match the planned split. It becomes worth it only when many services and apps run many tests at once. Before building one, compare existing experimentation platforms (for example GrowthBook, Statsig, Eppo, LaunchDarkly; named from general knowledge, not evaluated), and read how large companies built theirs ([section 9.1](#91-experimentation-platforms)). Most work like the shared function: a library in the backend assigns groups locally from downloaded settings and sends exposure events.

## 4. Checking the groups: sample ratio mismatch

### 4.1 The check

Before looking at any metric, compare the number of users in each group with the planned split, using a chi-squared goodness-of-fit test. For a 50/50 split with observed counts a and b:

```math
\chi^2 = \frac{(a - e)^2}{e} + \frac{(b - e)^2}{e}, \qquad e = \frac{a+b}{2}
```

with 1 degree of freedom. A common rule is to treat **p < 0.001** as a sample ratio mismatch (SRM). The threshold is strict because the check runs on every test.

### 4.2 Worked examples

| Control | Treatment | Treatment share | χ² | p-value | Verdict |
| --- | --- | --- | --- | --- | --- |
| 50,000 | 50,200 | 50.10% | 0.40 | 0.53 | Fine |
| 50,000 | 50,600 | 50.30% | 3.58 | 0.059 | Fine, but keep an eye on it |
| 50,000 | 51,200 | 50.59% | 14.23 | 0.00016 | SRM: don't trust the results |
| 1,000,000 | 1,005,000 | 50.12% | 12.47 | 0.00041 | SRM, though only 0.12 points off 50% |

The last row shows why you need the test rather than eyeballing the shares: with millions of users, a split that looks fine can still be far outside what chance allows.

### 4.3 What an SRM means and what to do

An SRM means some users went missing from, or were added to, one group, for a reason connected to the change. The results are then biased in an unknown direction, so **don't read the metrics until the cause is found.** Common causes:

- The treatment crashes or loads slower, so fewer treatment users get logged.
- Bot filtering removes more users from one group, because the change alters their behaviour.
- A redirect in one group loses some users.
- The trigger condition differs between groups.
- The split was changed during the test (ramp-up), and periods were mixed in the analysis.
- A data pipeline dropped or duplicated rows for one group.

Check SRM on the whole test and per segment (day, platform, browser, country). An SRM concentrated in one segment usually points to the cause.

## 5. Users from earlier tests

### 5.1 The problem: carry-over

A test can change users' behaviour after it ends. Users who saw a frustrating treatment may use the product less for weeks, and users who learned a new feature may keep using it. If the next test puts the *same* users in its treatment group, that group starts out different from control, and the difference is wrongly credited to the new change.

### 5.2 What to do

Re-randomizing each test is the standard practice; a fixed waiting period for everyone is needed only in a few cases, and its length should be measured, not guessed.

1. **Re-randomize for each experiment.** With the experiment ID in the hash ([section 3.2](#32-deterministic-hashing)), each test gets a fresh split, so the earlier test's control and treatment users are spread evenly over the new groups, and any leftover effect lands equally on both sides. This is the main defence and the reason not to reuse a fixed "treatment population". Without it (for example, groups from fixed user ID digits), the earlier treatment users become the new treatment users, and no waiting period fully fixes that.
2. **Check that the earlier groups are evenly spread.** Cross-tabulate the new groups against the earlier test's groups. Each new group should hold the same share of earlier-treatment users (a chi-squared test, as in [section 4](#4-checking-the-groups-sample-ratio-mismatch)). Also compare the new groups' key metrics in the weeks *before* the new test started: they should differ only by chance.
3. **Record each user's earlier group and use it in the analysis.**
   - As a check: estimate the new effect separately for earlier-control and earlier-treatment users. Similar estimates mean the earlier test doesn't matter for this one. Very different estimates mean the two changes interact, which needs to be understood before launching.
   - To reduce noise: add the earlier group as a covariate (an extra variable in the regression), so the leftover effect explains part of the variation between users instead of adding noise. Pre-experiment metrics can be used the same way (CUPED).
   - A worked example is in [section 5.3](#53-worked-example-two-tests-on-the-same-feature).

**When a waiting period is worth it.** Usually all three of these hold:

- the earlier change was "sticky": it changed habits or users' state (pricing, rewards or balances, notification frequency, onboarding);
- the new test changes the same feature or moves the same metric;
- you need the effect on users who never saw the earlier change, because that is the population after launch.

Measure the length: after the earlier test ends, plot its treatment group's metric against its control group's, day by day. When the gap has closed, the leftover effect is gone. That may take three days or five weeks.

**Cheaper alternatives to a waiting period for everyone:**

- **Exclude only the earlier test's treatment users.** Works well when that treatment group was small, for example a 10% split.
- **Keep a long-term holdout:** a small group, for example 5% of users, excluded from all tests. It gives an unaffected baseline at any time (example in [section 5.3](#53-worked-example-two-tests-on-the-same-feature)).

**Other cases:**

- **The earlier test's winner was launched to everyone:** every user now has the new default, so there are no earlier groups left to unbalance the new test. Only a short novelty effect may remain.
- **Version 2 of the same change:** re-randomize anyway, and check the result separately for users who saw version 1 (step 3). Comparing version 2 only against users who already saw version 1 measures familiarity, not the design.

### 5.3 Worked example: two tests on the same feature

The numbers in this example are made up to show the method.

**Setup.** A puzzle game runs two tests one after the other:

- **Test 1 (November):** the daily login reward. Control gets the default 50 coins a day; treatment gets 100 coins. Coins buy boosters that help pass hard levels. Users are split 50/50.
- **Test 2 (December):** the difficulty of levels 20–40. Control keeps the default levels; treatment gets easier versions. Users get a fresh split (a new experiment name in the hash).

The November reward is a sticky change: November treatment users still have extra coins in December. Because the December split is independent of November's, every December user falls into one of four kinds:

| | December control (default levels) | December treatment (easier levels) |
| --- | --- | --- |
| November control (50 coins a day) | kind 1 | kind 2 |
| November treatment (100 coins a day, extra coins left) | kind 3 | kind 4 |

**Checking the new effect within each earlier group** (step 3 of [section 5.2](#52-what-to-do)). The usual analysis compares the whole December treatment column with the whole December control column. The check makes the same comparison within each row. Levels completed per user in December:

| Users | December control | December treatment | Effect of easier levels |
| --- | --- | --- | --- |
| November control | 100 | 110 | +10 |
| November treatment | 120 | 122 | +2 |
| All users (the usual analysis) | 110 | 116 | +6 |

Easier levels help users who had the normal reward (+10) much more than users who still have extra coins for boosters (+2): those users were already getting past the hard levels. The overall +6 is a mix that describes neither kind of user. Which number to expect after launch depends on what future users look like:

- If the 100-coin reward was **not** launched, future users resemble the November control row: expect about +10, so the overall +6 understates the effect.
- If the 100-coin reward **was** launched to everyone, future users resemble the November treatment row: expect about +2, so the overall +6 overstates it.
- If the two rows had shown similar effects (say +6 and +7), the November test would not matter, and the overall number would be the one to use.

**A long-term holdout.** Each test compares a change with the *current* default, and the default keeps changing. Suppose the game launches new level designs in February, April and June, and each test showed +2% retention. That does not prove retention is now about 6% higher than in January: effects may not add up, short-term effects may fade, and one change may cancel part of another.

A holdout measures the total. In January, 5% of users are picked with the hash rule under its own name (for example `levels_holdout_2027`). They keep the January levels whatever is launched later, and are excluded from every test on levels. The other 95% get every launch and take part in tests as usual. In July:

| Group | 30-day retention in July |
| --- | --- |
| Holdout (January levels) | 40.0% |
| Everyone else (all launched changes) | 41.2% |

The three launches together added 1.2 points, far less than the three tests suggested. Costs: the 5% miss the improvements; test groups are slightly smaller; and the holdout ages, so most teams start a new one once or twice a year.

### 5.4 Running tests one after another

A common pattern: test A (control) against B in November, decide, then test C against D in December, with users re-randomized for the December test.

**The December comparison stays fair.** With a fresh split, the users who had B in November are spread evenly over C and D. Whatever B left behind affects both December groups equally and cancels out when C is compared with D. Carry-over from November can still cause three problems:

1. **More noise.** Leftover differences between users make the December metrics more variable, so the test needs a little more data to show the same effect.
2. **Different effects for different users.** D may work differently for users who had B than for users who had A, so the December result is an average over a mix in which half the users had B. Check D − C separately within the November A users and the November B users (step 3 of [section 5.2](#52-what-to-do), example in [section 5.3](#53-worked-example-two-tests-on-the-same-feature)).
3. **A result for a mix that won't last.** If B was not launched, its leftover effect fades, so the December result partly describes users who will soon behave differently. Waiting until the November gap closes, or reading the two November groups separately, deals with this.

**Change one thing per test.** Control is the current default; treatment is the default plus one change. Then the result says what that one change does.

- If C and D are both new versions and neither is the current default, the test shows which of the two is better, but not whether either beats the default. Include the default as control in an A/B/n test (one control, several treatments, each with its own group).
- If one treatment changes several things at once (for example, new level difficulty *and* new rewards), a win shows that the package works, but not which part helped.
- To test two changes that may interact, run them at the same time as a **2 × 2 factorial design**: each user gets an independent split for each change, giving four groups (neither change, change 1 only, change 2 only, both). One test period measures each change and whether they work together. The cost: each group gets a quarter of the users, and detecting the interaction itself needs much more data than detecting either change.

**Recommended sequence:**

1. November: default (A) against B, one change, fresh split. Decide whether to launch B.
2. Before December, if B was a sticky change: plot the November groups day by day until their gap closes ([section 5.2](#52-what-to-do)).
3. December: the new default (B if launched, otherwise A) against D, one change, fresh split.
4. In the December analysis: check D's effect separately for the November A and November B users.

### 5.5 Tests running at the same time

Users are usually in several tests at once. With independent salts, the tests' groups are spread evenly over each other, so each test's effect is measured fairly on average. Interactions (test A's change only works with test B's) are rare. When two tests change the same part of the product, make them mutually exclusive: put them in one **layer**, a set of buckets where each user is in at most one of the tests. Google described this design in its overlapping experiment infrastructure paper (see the resources).

## 6. A/A tests

An A/A test splits users into two groups that both get the **same** product. Any "significant" difference is a false positive, so an A/A test checks the testing system itself, not a product change.

### 6.1 When to run one

- When setting up a new experimentation system, assignment code or analysis pipeline.
- When adding a new metric, especially a ratio metric whose analysis unit differs from the randomization unit ([section 2.5](#25-analysis-unit-vs-randomization-unit)).
- After changing how users are assigned, logged or filtered.
- Continuously, as a background check: many companies keep an A/A test running at all times.
- When results look suspicious: too many significant results, or an SRM you can't explain.

### 6.2 What a healthy A/A test looks like

- **No SRM** ([section 4](#4-checking-the-groups-sample-ratio-mismatch)).
- **About α of metrics significant.** At α = 5%, about 1 metric in 20 shows p < 0.05 by chance. Clearly more than that means the variance is underestimated.
- **p-values spread evenly between 0 and 1** over many A/A runs. A pile-up near 0 means the variance is underestimated. A pile-up near 1 means it is overestimated, and real tests lose power.

### 6.3 A/A tests on historical data

You don't need live traffic to repeat an A/A test many times. Take a past period of data, split the users at random with the same hashing as production, compute the metrics and p-values, and repeat with different salts, for example 1,000 times. The share of p < 0.05 should be close to 5%, and the p-values should look uniform. This is cheap, and it catches most variance and pipeline errors before a real test runs.

## 7. Reading the result

- **Check first, in this order:** SRM, data quality, then pre-experiment balance. Only then look at the metrics.
- **Two proportions:** a z-test on the difference, with a confidence interval. Report the interval, for example "+0.4 points, 95% confidence interval (CI) +0.1 to +0.7", not only the p-value.
- **No peeking.** Checking the p-value every day and stopping the first time it drops below 0.05 makes the real false-positive rate far higher than 5%. Either fix the duration in advance, or use a sequential method designed for repeated looks.
- **Many metrics, many segments.** Testing 20 metrics or segments at α = 5% gives about one false positive by chance. Name the primary metric before the test, and treat surprising segment results as ideas for a new test, not conclusions.
- **Significant vs. worth it.** A tiny effect can be significant with millions of users. Decide in advance the smallest effect worth launching for.
- **Novelty.** Users may react to anything new at first. Compare the first week with the second: an effect that fades is often novelty.

## 8. Checklist for one test

Before the test:
- [ ] Hypothesis, primary metric and guardrail metrics written down
- [ ] Unit of randomization chosen; interference between users considered
- [ ] Sample size and duration computed (whole weeks); decision rule agreed
- [ ] Assignment salted with the experiment ID; trigger condition the same in both groups
- [ ] New metrics or pipeline checked with an A/A test

During the test:
- [ ] SRM check daily; no decisions on the primary metric before the planned end

After the test:
- [ ] SRM, data quality and pre-experiment balance checked
- [ ] Effect reported with a confidence interval; guardrails checked
- [ ] Segment results labelled as exploratory
- [ ] Carry-over noted for the next test on the same feature

## 9. Resources

Chosen from general knowledge; the titles and authors are well known, but I didn't open the links or check editions on 2026-12-18.

| Resource | Covers | Read it for |
| --- | --- | --- |
| Ron Kohavi, Diane Tang, Ya Xu, *Trustworthy Online Controlled Experiments* (Cambridge University Press, 2020) | The standard book on online A/B testing, by people who ran experimentation at Microsoft, Google and LinkedIn | Everything in these notes, in depth: start with its chapters on A/A tests and on sample ratio mismatch |
| Evan Miller, [Sample size calculator](https://www.evanmiller.org/ab-testing/sample-size.html) | Sample size for conversion rates | Checking your own calculations ([section 2](#2-sample-size)) |
| Evan Miller, ["How Not To Run an A/B Test"](https://www.evanmiller.org/how-not-to-run-an-ab-test.html) (2010) | Why peeking inflates false positives | A short read for [section 7](#7-reading-the-result) |
| Fabijan et al., "Diagnosing Sample Ratio Mismatch in Online Controlled Experiments" (KDD 2019) | Causes of SRM found at Microsoft and others, and how to diagnose them | [Section 4](#4-checking-the-groups-sample-ratio-mismatch) |
| Tang et al., ["Overlapping Experiment Infrastructure: More, Better, Faster Experimentation"](https://research.google/pubs/overlapping-experiment-infrastructure-more-better-faster-experimentation/) (KDD 2010, Google) | Layers, salting and running many tests at once | [Sections 3 and 5](#3-putting-users-into-groups) |
| Kohavi et al., "Trustworthy Online Controlled Experiments: Five Puzzling Outcomes Explained" (KDD 2012) | Real cases, including carry-over effects between tests | [Section 5](#5-users-from-earlier-tests) |
| Deng et al., "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data" (WSDM 2013) | CUPED: less variance, so shorter tests | [Section 2.4](#24-from-users-to-duration) |
| Kohavi et al., "Seven Rules of Thumb for Web Site Experimenters" (KDD 2014) | Practical lessons from thousands of tests | After the basics |

### 9.1 Experimentation platforms

How large companies built their experimentation platforms, and one open-source platform. Found by web search on 2026-12-18; only abstracts and search snippets were read, not the full papers or posts. "What it covers" below is from those snippets.

**Suggested order:** Google's paper, then LinkedIn's variant assignment post, then Microsoft's "Anatomy" paper; then Airbnb ERF if building the analysis on Airflow and Redshift, or GrowthBook if adopting a platform instead of building one.

**Assigning users to groups** (relates to [section 3](#3-putting-users-into-groups))

- **Google:** ["Overlapping Experiment Infrastructure: More, Better, Faster Experimentation"](https://research.google/pubs/overlapping-experiment-infrastructure-more-better-faster-experimentation/) (KDD 2010; authors listed as Diane Tang, Ashish Agarwal, Deirdre O'Brien, Mike Meyer), and a [2011 Google Research blog post](https://research.google/blog/overlapping-experiment-infrastructure-more-better-faster-experimentation/) about it. Traffic is split into *layers*; each layer splits users independently, so one user or search request can be in several experiments at once. The original description of running many tests at the same time without interference.
- **LinkedIn:** ["A/B testing variant assignment"](https://engineering.linkedin.com/blog/2020/a-b-testing-variant-assignment) (2020 blog post). Only the title was seen; from the title, it covers how users are put into groups.

**Overall platform design**

- **Microsoft ExP** (Experimentation Platform): ["The Anatomy of a Large-Scale Experimentation Platform"](https://www.microsoft.com/en-us/research/?p=683232) (IEEE ICSA 2018). Four parts: a portal where tests are set up, a service that serves the groups, log processing, and analysis; used from Bing to mobile apps and Windows. Also a post on [how the infrastructure changed over time](https://www.microsoft.com/en-us/research/articles/a-b-testing-infrastructure-changes-at-microsoft-exp/) and the team's [article index](https://www.microsoft.com/en-us/research/group/experimentation-platform-exp/articles/), with posts on sample ratio mismatch and variance reduction.
- **LinkedIn T-REX** (Targeting, Ramping and Experimentation): a 2020 blog series on its history, starting with [the prehistory post](https://engineering.linkedin.com/blog/2020/our-evolution-towards-t-rex--the-prehistory-of-experimentation-i). A post on [making the engine 20x faster](https://engineering.linkedin.com/blog/2020/making-the-linkedin-experimentation-engine-20x-faster) reports about 35,000 experiments running at the same time and up to 23 trillion assignments a day. [XLNT](https://engineering.linkedin.com/ab-testing/xlnt-platform-driving-ab-testing-linkedin) is the name used in older posts (2015–2017); how XLNT and T-REX relate was not visible in the search results.
- **Netflix XP** (Experimentation Platform): ["Engineering for a Science-Centric Experimentation Platform"](https://ar5iv.arxiv.org/html/1910.03878) (ICSE 2020), a design built on trustworthiness, scalability and inclusivity; and the [Netflix research page on experimentation](https://research.netflix.com/research-area/experimentation-and-causal-inference). The Netflix tech blog also has a two-part series, "Sequential A/B Testing Keeps the World Streaming Netflix", on checking results safely while a test runs (no link or date found).

**The analysis side** (closest to data engineering work)

- **Airbnb ERF** (Experiment Reporting Framework): [the original post](https://medium.com/airbnb-engineering/experiment-reporting-framework-4e3fcd29e6c0) and [a later post](https://medium.com/airbnb-engineering/experiment-reporting-framework-f3faca569e0c). ERF started as a daily batch job, was rewritten in Python to run on Airflow, and precomputes about 50 breakdowns per metric.
- **Uber XP** (Experimentation Platform): ["XP"](https://www.uber.com/blog/xp/) and ["Under the Hood of Uber's Experimentation Platform"](https://www.uber.com/blog/experimentation-platform/). Over 1,000 experiments running at any time; Welch's t-test is the default for continuous metrics; a recommendation engine helps users find metrics among more than 1,000.

**A platform to adopt instead of building one**

- **GrowthBook** (open source): [docs overview](https://docs.growthbook.io/overview), [quick start](https://docs.growthbook.io/quick-start), [warehouse-native page](https://www.growthbook.io/platform/warehouse-native). Libraries for each language assign groups inside the backend from settings downloaded as a JSON file (no network call per request), and the analysis runs as SQL against the data warehouse; Redshift is listed as supported. The free Starter plan includes unlimited feature flags and experiments. Most of these claims come from GrowthBook's own pages.
