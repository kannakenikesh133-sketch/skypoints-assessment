CREATE OR REPLACE TEMP TABLE REDEMPTION_CHECK AS
SELECT r.record_id, r.payload:member_id::VARCHAR member_id, TRY_TO_DATE(r.payload:feed_date::VARCHAR,'YYYYMMDD') feed_date, f.value:txn_id::VARCHAR txn_id, TRY_TO_DATE(f.value:txn_date::VARCHAR,'YYYYMMDD') txn_date, f.value:partner::VARCHAR partner, TRY_TO_NUMBER(f.value:miles_redeemed::VARCHAR) miles_redeemed, f.value:status::VARCHAR status, f.value AS detail
FROM RAW_REDEMPTIONS r, LATERAL FLATTEN(INPUT=>r.payload:redemptions, OUTER=>TRUE) f;
INSERT INTO QUARANTINE SELECT record_id,'Invalid redemption',detail FROM REDEMPTION_CHECK WHERE member_id IS NULL OR feed_date IS NULL OR txn_id IS NULL OR txn_date IS NULL OR partner IS NULL OR miles_redeemed IS NULL OR miles_redeemed<=0 OR status IS NULL;
DELETE FROM REDEMPTIONS;
INSERT INTO REDEMPTIONS SELECT member_id,feed_date,txn_id,txn_date,partner,miles_redeemed,status FROM REDEMPTION_CHECK WHERE member_id IS NOT NULL AND feed_date IS NOT NULL AND txn_id IS NOT NULL AND txn_date IS NOT NULL AND partner IS NOT NULL AND miles_redeemed>0 AND status IS NOT NULL QUALIFY ROW_NUMBER() OVER(PARTITION BY member_id,txn_id ORDER BY feed_date DESC,record_id DESC)=1;
