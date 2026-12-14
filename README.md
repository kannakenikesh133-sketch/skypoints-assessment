# SkyPoints loyalty pipeline

Snowflake is the transformation engine; Python adapts CSV, Excel and H/D records to canonical JSON. Raw tables retain original records and file metadata. SQL validates and types records, quarantines failures, computes age and staleness, selects one current profile per member, routes to five physical country tables and flattens redemption arrays. Target refresh is transactional. Join `REDEMPTIONS r LEFT JOIN MEMBER_CURRENT m ON r.member_id=m.member_id` to retain unmatched transactions.

## Setup and run
Use Python 3.11+, Git and a Snowflake account. Create a dedicated database/schema and warehouse with a role permitted to create tables and perform DML. Example (as an authorized administrator):
```sql
CREATE DATABASE IF NOT EXISTS SKYPOINTS;
CREATE SCHEMA IF NOT EXISTS SKYPOINTS.PIPELINE;
CREATE WAREHOUSE IF NOT EXISTS SKYPOINTS_WH WAREHOUSE_SIZE='XSMALL' AUTO_SUSPEND=60 AUTO_RESUME=TRUE;
```
### Install dependencies

```sh
python -m pip install -r requirements.txt
```

### Snowflake authentication

The pipeline uses RSA key-pair authentication
(SNOWFLAKE_JWT) for secure Snowflake connectivity.

Generate an RSA key pair and register the public key
with your Snowflake user before running the pipeline.

Configure the following environment variables
in PowerShell:

```powershell
$env:SNOWFLAKE_ACCOUNT="YOUR_ACCOUNT_IDENTIFIER"
$env:SNOWFLAKE_USER="YOUR_LOGIN_NAME"
$env:SNOWFLAKE_AUTHENTICATOR="SNOWFLAKE_JWT"
$env:SNOWFLAKE_PRIVATE_KEY_FILE="PATH_TO_PRIVATE_KEY"
$env:SNOWFLAKE_WAREHOUSE="SKYPOINTS_WH"
$env:SNOWFLAKE_DATABASE="SKYPOINTS"
$env:SNOWFLAKE_SCHEMA="PIPELINE"
```

The current implementation uses the SYSADMIN role.
Ensure the user has the required role and permissions.

Keep private keys and credentials outside the Git
repository. Never commit passwords, private keys,
or sensitive source data.

Run from repository root:
```sh
python -m src.pipeline --feed-date 2024-01-15 --member IND=data/IND.csv --member USA=data/USA.csv --member AUS=data/AUS.xlsx --member HD=data/example.hd --redemption data/example.json
python -m pytest -q
```
For live integration testing set `RUN_SNOWFLAKE_TESTS=1` and run `python -m pytest -q`. Use a dedicated database with permission to create the SKYPOINTS_TEST schema; never point this test at production. Use a fresh test schema for repeatable results.

## Source findings and assumptions

The public repository includes synthetic H/D member records and JSON redemption transactions. Original assessment source files are excluded for privacy.

The pipeline supports CSV, Excel, H/D and JSON feeds, including country normalization, date standardization, duplicate handling and invalid-record quarantine.

Member ID is assumed to be a globally unique identifier. If IDs are country-specific, a global identity mapping is required.

Latest-record selection uses feed date, last flight date, enrollment date and a stable record hash as deterministic ordering criteria.

Age and stale-member status are evaluated at run date.

The complete synthetic demo includes CSV, Excel, H/D and JSON feeds. Live Snowflake execution verified 11 raw member records, 10 valid current members, 1 quarantined record and 2 redemption transactions across five countries.

## Verification
```sql
SELECT country, COUNT(*) FROM MEMBER_CURRENT GROUP BY country;
SELECT * FROM QUARANTINE;
SELECT * FROM REDEMPTIONS;
SELECT member_id, COUNT(*) FROM MEMBER_CURRENT GROUP BY member_id HAVING COUNT(*)>1;
```
All four automated tests passed on 2026-12-14 using the synthetic public dataset, including three local parser tests and one live Snowflake integration test. Integration testing validated country movement, pipeline reruns, quarantine handling and redemption flattening. No tests failed or were skipped. Original assessment source files are excluded from the public repository for privacy.

## Scale and limitations
This runnable prototype uses row-wise connector inserts and full-history target rebuilds for clarity, not a billion-row production benchmark. At scale, normalize files in parallel to compressed Parquet/JSON, upload to object storage, use Snowflake COPY INTO or Snowpipe, file manifests and load audit tables, batch IDs, Streams/Tasks or orchestration, and incremental MERGE of changed member IDs with transactional deletion from former country tables. Schedule daily age/stale refresh independently. Serialize writers to avoid concurrent raw duplicates. Add schema drift alerts, rejected-file tracking, metrics, access controls, retention and cost monitoring. Malformed JSON documents currently fail ingestion; production should quarantine file-level errors. Live Snowflake SQL execution and functional integration testing have been verified. Production-scale throughput and performance benchmarking remain unverified.

AI assisted implementation and documentation; review assumptions, execute tests and understand the code before submission. Git history records actual implementation steps in the assistant workspace; do not misrepresent it as personally authored work.





