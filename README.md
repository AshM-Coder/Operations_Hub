# AI Operations Hub
A relational operations workspace for Samplewell Bio *(fictional company)*, which brings together the company’s workforce, vendors, softwares and tasks.

I built it to compare 2 ways of finding operational problems that are, automated checks in Python and Claude reading the raw data

**Notion link:** https://app.notion.com/p/Operations-Hub-4461d3cdf809808b9140fb86ef5ba74e?source=copy_link

## How it works
1. Python reads the 4 databases through the Notion API and flags problems
2. Claude reviews the same data separately
3. The findings are checked and reviewed
4. A weekly brief is drafted
5. Python posts the brief to Notion

## Automated Checks
| Area | Automated Check|
|---|---|
|Tasks| - Overdue tasks <br>- Tasks assigned to people who have left|
|Software| - Tools with no owner <br>- Tools owned by people who have left <br>- Tools unused for over sixty days|
|Vendors|- Deadlines for renewal missed or due within 30 days|
|People|- New joiners with no assigned managers or no preparation task <br>- People whose managers have left|

## Results
The sample data contained 15 planted problems
| |Automated Checks|Claude|
|---|---|---|
|Found|11|14|
|Missed|4|1|
|False alarms|0|0|

## Why each method missed what it missed
Claude identified 14 of the 15 issues. 
It also spotted the overlap between Meetlark and Callnest, but wasn't certain enough to flag it as a definite issue, so it included it under "Worth checking" instead. 
It raised five other points in the same section, although none were confirmed. 
Overall, its findings were accurate, but the response was much longer than necessary.

The rules missed four issues and didn't raise any false alarms. 
However, they only picked up on things they had specifically been designed to check. 
For example, seat numbers weren't included in the rules, so the excess seats went unnoticed. 
Similarly, Tomás's laptop and Daniel's access removal both had assigned owners and dates, but the rules didn't check whether those dates matched Tomás's start date or Daniel's leaving date. 
The Meetlark and Callnest overlap was also harder to catch because their intended uses were described differently, meaning it required some judgement rather than a straightforward rule-based check.

## Limitations
- **Small synthetic dataset:** results are a demonstration and may not reflect real company data.
- **Potential bias:** Claude helped create the data and planted problems, which may have favoured its audit.
- **Single run:** the Claude audit was run once, so results may vary.

## Run it yourself
You need a free Notion account and Python 3.9 or later.

1. **Copy the databases:** open the [Operations Hub](https://app.notion.com/p/Operations-Hub-4461d3cdf809808b9140fb86ef5ba74e?source=copy_link) and click **Duplicate**. This adds all four databases to your own Notion.
2. **Get your token:** create one at [notion.so/developers/tokens](https://www.notion.so/developers/tokens) with the **Notion API** option. Keep it private.
3. **Get your database IDs:** open each database in your copy, then click the settings icon > **Manage data sources** > **Copy data source ID**.
4. **Get your page link:** open your copy of the hub, click **•••** at the top right, then **Copy link**.
5. **Run it:** download this repository, open a terminal in its folder, and enter these one at a time:

```
python -m pip install -r requirements.txt
python ops_check.py export
python ops_check.py check
python ops_check.py post brief.md
```

The script asks for your token each time and never saves it. `check` should give 11 findings.

## Note on AI use:
I built the Notion workspace, understood the data and devised suitable rules for the automated checks to be run by python.
I also ran the test, scored the results and reviewed the brief before publishing to Notion. 
Claude helped create the data and the planted problems. It also helped to write the python code and drafted the audit prompt and brief.
