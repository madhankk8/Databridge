# Synthetic walkthrough

For a free offline demonstration run `python -m pytest -v`. Read the mock sequences alongside the tests. For live use, first authorize spending and follow README.md. Model wording and tool order can vary.

1. Start with “My Power BI dataflow stopped refreshing yesterday.” Look for a focused question. Supply “It is shared, scheduled and currently uses my personal Entra ID.” Check the investigation for a comparison against shared identity policy.
2. When a test is proposed, choose **That didn’t work**. Add “The approved functional owner retried and received insufficient privileges on schema ACCESS.” Expect the agent to investigate authorization and ask for administrator review. It cannot inspect live grants.
3. Ask for a support draft. Decline and verify no download appears. In a new message request the draft again and approve after reviewing it. Download it locally. No support request is sent.
4. Start a new chat. Say “I intend to report from QA. I thought this was QA_WH. Here is my source.” Include this synthetic snippet.

```
let
    Source = Snowflake.Databases("example","DEV_WH",[Role="DEV_READER"]),
    Database = Source{[Name="DEV_DB",Kind="Database"]}[Data]
in
    Database
```

5. Check whether the model identifies contradictory evidence, asks which query is active and proposes the QA reporting settings. Simulate a successful test by choosing **I tested it and it worked**. Check the sidebar for confirmation.
